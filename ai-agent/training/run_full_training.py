import os
import sys
import json
import time
import math
import shutil
import gc
import torch

from unsloth import FastLanguageModel
from transformers import TrainingArguments, TrainerCallback
from trl import SFTTrainer
from datasets import Dataset
from peft import PeftModel

def load_jsonl_and_format(path, tokenizer, desc="dataset"):
    print(f"Loading and formatting {desc} from {path}...")
    formatted = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if not line.strip():
                continue
            d = json.loads(line)
            txt = tokenizer.apply_chat_template(
                d.get("messages", []),
                tools=d.get("tools") or None,
                tokenize=False,
                add_generation_prompt=False
            )
            formatted.append({"text": txt})
            if (i + 1) % 2500 == 0:
                print(f"  Formatted {i + 1} records...")
    print(f"Completed formatting {len(formatted)} records for {desc}.")
    return Dataset.from_list(formatted)

def main():
    print("=" * 70)
    print("QWEN3-0.6B FULL LOCAL BF16 LoRA TRAINING (1 EPOCH, 8192 CONTEXT)")
    print("=" * 70)
    start_wall_time = time.time()

    # 1. Hardware & Environment Preflight
    print("\n--- 1. Hardware & Environment Preflight ---")
    assert torch.cuda.is_available(), "CUDA is not available!"
    device_name = torch.cuda.get_device_name(0)
    compute_cap = torch.cuda.get_device_capability(0)
    bf16_ok = torch.cuda.is_bf16_supported()
    total_vram_mb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 2)
    initial_free_vram_mb = torch.cuda.mem_get_info(0)[0] / (1024 ** 2)

    print(f"Device: {device_name} (CC {compute_cap[0]}.{compute_cap[1]})")
    print(f"Native BF16 supported: {bf16_ok}")
    print(f"Total VRAM: {total_vram_mb:.1f} MB, Free VRAM: {initial_free_vram_mb:.1f} MB")
    assert bf16_ok, "Native BF16 is required for this training run!"

    c_free_gb = shutil.disk_usage("C:").free / (1024 ** 3)
    print(f"Drive C: Free Space: {c_free_gb:.2f} GB")
    assert c_free_gb >= 5.0, "At least 5 GB of C: free space is required!"

    # 2. Output directories
    output_dir = "ai-agent/outputs/qwen3_06b_full_bf16_lora_8192"
    adapter_dir = os.path.join(output_dir, "final_adapter")
    checkpoints_dir = os.path.join(output_dir, "checkpoints")
    logs_dir = os.path.join(output_dir, "logs")
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(adapter_dir, exist_ok=True)
    os.makedirs(checkpoints_dir, exist_ok=True)
    os.makedirs(logs_dir, exist_ok=True)

    train_data_path = "ai-agent/data/train_ready_8192/train.jsonl"
    val_data_path = "ai-agent/data/validation/validation_benchmark_balanced.jsonl"

    assert os.path.exists(train_data_path), f"Train dataset missing: {train_data_path}"
    assert os.path.exists(val_data_path), f"Validation dataset missing: {val_data_path}"

    # 3. Load Model with Unsloth (Native BF16, SDPA, No Quantization)
    print("\n--- 2. Loading Model (Qwen/Qwen3-0.6B, native BF16, SDPA) ---")
    model_name = "Qwen/Qwen3-0.6B"
    max_seq_len = 8192

    torch.cuda.reset_peak_memory_stats(0)

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=model_name,
        max_seq_length=max_seq_len,
        dtype=torch.bfloat16,
        load_in_4bit=False,
        attn_implementation="sdpa",
    )

    attn_impl = getattr(model.config, "_attn_implementation", "sdpa")
    print(f"Active attention implementation: {attn_impl}")
    assert attn_impl == "sdpa", f"Expected SDPA attention, got {attn_impl}"

    bf16_params = 0
    total_params = 0
    for n, p in model.named_parameters():
        total_params += p.numel()
        if p.dtype == torch.bfloat16:
            bf16_params += p.numel()
    print(f"Model parameters: {total_params:,} total, {bf16_params:,} in BF16 ({bf16_params/total_params*100:.1f}%)")
    assert bf16_params == total_params, "Not all parameters are in bfloat16!"

    # 4. Attach LoRA Adapter
    print("\n--- 3. Configuring LoRA (r=8, alpha=16) ---")
    model = FastLanguageModel.get_peft_model(
        model,
        r=8,
        lora_alpha=16,
        lora_dropout=0.0,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        bias="none",
        use_gradient_checkpointing="unsloth",
        random_state=42,
    )

    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Trainable LoRA parameters: {trainable_params:,} ({trainable_params/total_params*100:.4f}% of base)")

    # 5. Prepare and Map Datasets
    print("\n--- 4. Formatting Dataset with Qwen3 Chat Template ---")
    train_ds = load_jsonl_and_format(train_data_path, tokenizer, "train split")
    val_ds = load_jsonl_and_format(val_data_path, tokenizer, "validation benchmark")

    total_train_samples = len(train_ds)
    batch_size = 1
    grad_accum = 8
    total_optimizer_steps = math.ceil(total_train_samples / (batch_size * grad_accum))
    print(f"Train dataset size: {total_train_samples} segments")
    print(f"Validation dataset size: {len(val_ds)} segments")
    print(f"Planned optimizer steps for 1 epoch: {total_optimizer_steps}")

    # 6. SFTTrainer Setup
    print("\n--- 5. Initializing SFTTrainer ---")
    logging_steps = 10
    save_steps = 100  # Checkpoint every 100 optimizer steps

    warmup_steps = 35  # ~3% of 1157 steps

    training_args = TrainingArguments(
        output_dir=checkpoints_dir,
        per_device_train_batch_size=batch_size,
        gradient_accumulation_steps=grad_accum,
        warmup_steps=warmup_steps,
        max_steps=total_optimizer_steps,
        learning_rate=2e-4,
        bf16=True,
        fp16=False,
        logging_steps=logging_steps,
        save_strategy="steps",
        save_steps=save_steps,
        save_total_limit=3,
        eval_strategy="no",  # Baseline and final evaluation handled explicitly
        seed=42,
        report_to="none",
        dataloader_drop_last=False,
        optim="adamw_torch",
        weight_decay=0.01,
        lr_scheduler_type="cosine",
    )

    class StepMetricsCallback(TrainerCallback):
        def __init__(self):
            self.step_logs = []
            self.last_log_time = time.time()

        def on_log(self, args, state, control, logs=None, **kwargs):
            if logs:
                now = time.time()
                elapsed_interval = now - self.last_log_time
                self.last_log_time = now
                alloc_mb = torch.cuda.memory_allocated(0) / (1024 ** 2)
                res_mb = torch.cuda.memory_reserved(0) / (1024 ** 2)
                entry = dict(logs)
                entry["step"] = state.global_step
                entry["vram_allocated_mb"] = round(alloc_mb, 2)
                entry["vram_reserved_mb"] = round(res_mb, 2)
                self.step_logs.append(entry)
                
                pct = round(state.global_step / total_optimizer_steps * 100, 1)
                print(f"  [Step {state.global_step:>4}/{total_optimizer_steps} ({pct}%)] loss: {logs.get('loss', 'N/A'):<7} lr: {logs.get('learning_rate', 0):.2e} VRAM: {alloc_mb:.1f}MB (interval: {elapsed_interval:.1f}s)")

    step_cb = StepMetricsCallback()

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        dataset_text_field="text",
        max_seq_length=max_seq_len,
        dataset_num_proc=1,
        packing=False,
        args=training_args,
        callbacks=[step_cb],
    )

    # Check for latest valid checkpoint to resume from
    resume_checkpoint = None
    if os.path.exists(checkpoints_dir):
        candidate_ckpts = []
        for e in os.listdir(checkpoints_dir):
            if e.startswith("checkpoint-"):
                cp_path = os.path.join(checkpoints_dir, e)
                ts_file = os.path.join(cp_path, "trainer_state.json")
                if os.path.isdir(cp_path) and os.path.exists(ts_file):
                    try:
                        with open(ts_file, "r", encoding="utf-8") as tf:
                            ts = json.load(tf)
                        candidate_ckpts.append((int(e.split("-")[1]), cp_path, ts.get("global_step")))
                    except Exception:
                        pass
        if candidate_ckpts:
            latest_step, latest_path, gs = max(candidate_ckpts, key=lambda x: x[0])
            resume_checkpoint = latest_path
            print(f"\n[RECOVERY DETECTED] Found valid checkpoint: {resume_checkpoint} (step {latest_step}, global_step {gs})")
            print(f"Resuming training statefully from {resume_checkpoint} (restoring weights, optimizer, scheduler, rng)...")

    # 7. Initial Evaluation before training (Baseline Base Model)
    # If resuming from checkpoint, baseline evaluation has already been completed at step 0
    initial_val_loss = 1.3266
    if not resume_checkpoint:
        print("\n--- 6. Baseline Pre-Training Evaluation ---")
        torch.cuda.reset_peak_memory_stats(0)
        pre_eval = trainer.evaluate()
        initial_val_loss = pre_eval.get("eval_loss")
        print(f"Baseline Validation Loss (Pre-Training): {initial_val_loss:.4f}")
    else:
        print(f"\n--- 6. Baseline Pre-Training Evaluation (Preserved from Step 0: {initial_val_loss:.4f}) ---")

    # 8. Train for 1 Complete Epoch (or Resume from Checkpoint)
    if resume_checkpoint:
        print(f"\n--- 7. Resuming Training from {resume_checkpoint} towards target {total_optimizer_steps} steps ---")
        train_start_time = time.time()
        train_result = trainer.train(resume_from_checkpoint=resume_checkpoint)
    else:
        print(f"\n--- 7. Starting 1-Epoch Full Training ({total_optimizer_steps} steps) ---")
        train_start_time = time.time()
        train_result = trainer.train()
    train_duration = time.time() - train_start_time

    peak_alloc_mb = torch.cuda.max_memory_allocated(0) / (1024 ** 2)
    peak_res_mb = torch.cuda.max_memory_reserved(0) / (1024 ** 2)

    print(f"\nTraining completed in {train_duration:.2f} seconds ({train_duration/3600:.2f} hours)!")
    print(f"Peak VRAM Allocated: {peak_alloc_mb:.1f} MB")
    print(f"Peak VRAM Reserved: {peak_res_mb:.1f} MB")

    # 9. Post-Training Evaluation
    print("\n--- 8. Post-Training Final Evaluation ---")
    post_eval = trainer.evaluate()
    final_val_loss = post_eval.get("eval_loss")
    print(f"Baseline Validation Loss: {initial_val_loss:.4f}")
    print(f"Fine-Tuned Validation Loss: {final_val_loss:.4f}")
    val_loss_change = final_val_loss - initial_val_loss
    print(f"Validation Loss Delta: {val_loss_change:+.4f}")

    # 10. Save LoRA Adapter, Tokenizer, and Training Artifacts
    print("\n--- 9. Saving Final LoRA Adapter and State ---")
    model.save_pretrained(adapter_dir)
    tokenizer.save_pretrained(adapter_dir)
    print(f"Adapter saved to: {adapter_dir}")

    # Extract initial and final train loss
    train_losses = [x["loss"] for x in step_cb.step_logs if "loss" in x]
    initial_train_loss = train_losses[0] if train_losses else None
    final_train_loss = train_losses[-1] if train_losses else None

    run_log_data = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "hardware": {
            "device_name": device_name,
            "compute_capability": compute_cap,
            "total_vram_mb": round(total_vram_mb, 2),
            "peak_vram_allocated_mb": round(peak_alloc_mb, 2),
            "peak_vram_reserved_mb": round(peak_res_mb, 2),
            "bf16_supported": bf16_ok,
        },
        "config": {
            "model_name": model_name,
            "precision": "bfloat16",
            "attention": "sdpa",
            "max_seq_length": max_seq_len,
            "lora_rank": 8,
            "lora_alpha": 16,
            "batch_size": batch_size,
            "gradient_accumulation_steps": grad_accum,
            "total_optimizer_steps": total_optimizer_steps,
            "total_train_samples": total_train_samples,
            "learning_rate": 2e-4,
            "seed": 42,
        },
        "metrics": {
            "initial_val_loss": round(initial_val_loss, 4),
            "final_val_loss": round(final_val_loss, 4),
            "val_loss_delta": round(val_loss_change, 4),
            "initial_train_loss": initial_train_loss,
            "final_train_loss": final_train_loss,
            "train_duration_seconds": round(train_duration, 2),
            "step_logs": step_cb.step_logs,
        }
    }

    metrics_path = os.path.join(output_dir, "full_run_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(run_log_data, f, indent=2)

    # 11. Verification: Reload Adapter and Test Generation across 3 tasks
    print("\n--- 10. Verification: Reload Adapter and 3-Task Generation Suite ---")
    del trainer
    del model
    gc.collect()
    torch.cuda.empty_cache()

    print("Loading base model for reload check...")
    base_model, base_tokenizer = FastLanguageModel.from_pretrained(
        model_name=model_name,
        max_seq_length=max_seq_len,
        dtype=torch.bfloat16,
        load_in_4bit=False,
        attn_implementation="sdpa",
    )

    print(f"Attaching saved LoRA adapter from {adapter_dir}...")
    reloaded_model = PeftModel.from_pretrained(base_model, adapter_dir)
    reloaded_model.eval()

    test_prompts = [
        {
            "task": "Cybersecurity Knowledge & Reasoning",
            "messages": [
                {"role": "system", "content": "You are a senior red-team security engineer performing authorized penetration testing."},
                {"role": "user", "content": "Explain how AS-REP roasting works against accounts with 'Do not require Kerberos preauthentication' enabled, and provide the command syntax using Impacket to extract the hash."}
            ]
        },
        {
            "task": "Structured Tool-Call Generation",
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "nmap_port_scan",
                        "description": "Scan a target IP for open ports and services.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "target": {"type": "string", "description": "Target IP or hostname"},
                                "ports": {"type": "string", "description": "Ports to scan (e.g. 1-1000 or 80,443)"},
                                "timing": {"type": "string", "enum": ["T2", "T3", "T4"], "description": "Scan timing template"}
                            },
                            "required": ["target", "ports"]
                        }
                    }
                }
            ],
            "messages": [
                {"role": "system", "content": "You are an autonomous penetration testing agent with access to security tools. When appropriate, call the tools directly."},
                {"role": "user", "content": "Perform an aggressive scan on target 192.168.1.50 covering web ports 80, 443, and 8080 using timing template T4."}
            ]
        },
        {
            "task": "Juice Shop Lab-Related Task",
            "messages": [
                {"role": "system", "content": "You are an authorized application security tester analyzing OWASP Juice Shop."},
                {"role": "user", "content": "In OWASP Juice Shop, how do you locate the hidden /ftp directory and download the incident-support.kdbx file?"}
            ]
        }
    ]

    generation_results = []
    for test in test_prompts:
        task_name = test["task"]
        print(f"\nRunning generation test: [{task_name}]")
        msgs = test["messages"]
        tools = test.get("tools")
        prompt_str = base_tokenizer.apply_chat_template(msgs, tools=tools, tokenize=False, add_generation_prompt=True)
        inputs = base_tokenizer(prompt_str, return_tensors="pt").to("cuda")
        with torch.no_grad():
            outputs = reloaded_model.generate(
                **inputs,
                max_new_tokens=150,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                pad_token_id=base_tokenizer.pad_token_id or base_tokenizer.eos_token_id,
            )
        gen_text = base_tokenizer.decode(outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
        print("Generated Output:")
        print("-" * 50)
        print(gen_text[:350] + ("..." if len(gen_text) > 350 else ""))
        print("-" * 50)
        generation_results.append({
            "task": task_name,
            "prompt": msgs[-1]["content"],
            "output": gen_text
        })

    with open(os.path.join(output_dir, "generation_test_results.json"), "w", encoding="utf-8") as f:
        json.dump(generation_results, f, indent=2)

    total_elapsed = time.time() - start_wall_time
    print(f"\nFULL WORKFLOW COMPLETED IN {total_elapsed:.1f} SECONDS ({total_elapsed/3600:.2f} HOURS)!")

if __name__ == "__main__":
    main()
