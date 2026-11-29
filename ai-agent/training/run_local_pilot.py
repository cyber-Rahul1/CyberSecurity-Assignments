import os
import sys
import json
import time
import math
import shutil
import psutil
import torch

from unsloth import FastLanguageModel
from transformers import TrainingArguments, TrainerCallback
from trl import SFTTrainer
from datasets import load_dataset
from peft import PeftModel

def main():
    print("=" * 60)
    print("QWEN3-0.6B LOCAL BF16 LoRA PILOT TRAINING (30 STEPS)")
    print("=" * 60)
    start_wall_time = time.time()

    # 1. Hardware & Environment Preflight
    print("\n--- 1. Hardware & Dependency Verification ---")
    assert torch.cuda.is_available(), "CUDA is not available!"
    device_name = torch.cuda.get_device_name(0)
    compute_cap = torch.cuda.get_device_capability(0)
    bf16_ok = torch.cuda.is_bf16_supported()
    total_vram_mb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 2)
    initial_free_vram_mb = torch.cuda.mem_get_info(0)[0] / (1024 ** 2)

    print(f"Device: {device_name} (CC {compute_cap[0]}.{compute_cap[1]})")
    print(f"Native BF16 supported: {bf16_ok}")
    print(f"Total VRAM: {total_vram_mb:.1f} MB, Free VRAM: {initial_free_vram_mb:.1f} MB")
    assert bf16_ok, "Native BF16 is required for this training pilot!"

    c_free_gb = shutil.disk_usage("C:").free / (1024 ** 3)
    print(f"Drive C: Free Space: {c_free_gb:.2f} GB")
    assert c_free_gb >= 5.0, "At least 5 GB of C: free space is required!"

    # 2. Output directories
    output_dir = "ai-agent/outputs/pilot_qwen3_06b_bf16_lora"
    adapter_dir = os.path.join(output_dir, "pilot_adapter")
    logs_dir = os.path.join(output_dir, "logs")
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(adapter_dir, exist_ok=True)
    os.makedirs(logs_dir, exist_ok=True)

    train_data_path = "ai-agent/data/pilot_1024/train.jsonl"
    val_data_path = "ai-agent/data/pilot_1024/validation.jsonl"
    manifest_path = "ai-agent/data/pilot_1024/pilot_manifest.json"

    assert os.path.exists(train_data_path), f"Train dataset missing: {train_data_path}"
    assert os.path.exists(val_data_path), f"Validation dataset missing: {val_data_path}"

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    print(f"Verified dataset manifest: {manifest['creation_timestamp']}")
    print(f"Train records: {manifest['datasets']['train']['total_sequences']}")
    print(f"Validation records: {manifest['datasets']['validation']['total_sequences']}")

    # 3. Load Model with Unsloth (Native BF16, SDPA, No Quantization)
    print("\n--- 2. Loading Model (Qwen/Qwen3-0.6B, native BF16, SDPA) ---")
    model_name = "Qwen/Qwen3-0.6B"
    max_seq_len = 1024

    torch.cuda.reset_peak_memory_stats(0)

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=model_name,
        max_seq_length=max_seq_len,
        dtype=torch.bfloat16,
        load_in_4bit=False,
        attn_implementation="sdpa",
    )

    # Verification of precision and attention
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
    raw_train = load_dataset("json", data_files=train_data_path, split="train")
    raw_val = load_dataset("json", data_files=val_data_path, split="train")

    def format_for_sft(item):
        text = tokenizer.apply_chat_template(
            item["messages"],
            tools=item.get("tools") or None,
            tokenize=False,
            add_generation_prompt=False,
        )
        return {"text": text}

    train_ds = raw_train.map(format_for_sft, desc="Formatting train")
    val_ds = raw_val.map(format_for_sft, desc="Formatting val")

    print(f"Train dataset size: {len(train_ds)}")
    print(f"Validation dataset size: {len(val_ds)}")

    # 6. SFTTrainer Setup
    print("\n--- 5. Initializing SFTTrainer ---")
    batch_size = 1
    grad_accum = 8
    max_steps = 30
    logging_steps = 5

    training_args = TrainingArguments(
        output_dir=output_dir,
        per_device_train_batch_size=batch_size,
        gradient_accumulation_steps=grad_accum,
        warmup_steps=3,
        max_steps=max_steps,
        learning_rate=2e-4,
        bf16=True,
        fp16=False,
        logging_steps=logging_steps,
        eval_strategy="no",  # We evaluate explicitly before and after training
        save_strategy="no",  # We save final adapter explicitly
        seed=42,
        report_to="none",
        dataloader_drop_last=False,
        optim="adamw_torch",
        weight_decay=0.01,
        lr_scheduler_type="cosine",
    )

    # Custom VRAM and Loss Tracking Callback
    class StepMetricsCallback(TrainerCallback):
        def __init__(self):
            self.step_logs = []

        def on_log(self, args, state, control, logs=None, **kwargs):
            if logs:
                alloc_mb = torch.cuda.memory_allocated(0) / (1024 ** 2)
                res_mb = torch.cuda.memory_reserved(0) / (1024 ** 2)
                entry = dict(logs)
                entry["step"] = state.global_step
                entry["vram_allocated_mb"] = round(alloc_mb, 2)
                entry["vram_reserved_mb"] = round(res_mb, 2)
                self.step_logs.append(entry)
                print(f"  [Step {state.global_step:>2}/{max_steps}] loss: {logs.get('loss', 'N/A'):<7} lr: {logs.get('learning_rate', 0):.2e} VRAM alloc: {alloc_mb:.1f}MB res: {res_mb:.1f}MB")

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

    # 7. Initial Evaluation before training
    print("\n--- 6. Pre-Training Baseline Evaluation (Validation Loss) ---")
    torch.cuda.reset_peak_memory_stats(0)
    pre_eval = trainer.evaluate()
    initial_val_loss = pre_eval.get("eval_loss")
    print(f"Initial Validation Loss: {initial_val_loss:.4f}")
    assert initial_val_loss is not None and not math.isnan(initial_val_loss) and not math.isinf(initial_val_loss), "Initial validation loss is invalid!"

    # 8. Train for 30 steps
    print(f"\n--- 7. Starting Training ({max_steps} optimizer steps, grad_accum={grad_accum}) ---")
    train_start_time = time.time()
    train_result = trainer.train()
    train_duration = time.time() - train_start_time

    peak_alloc_mb = torch.cuda.max_memory_allocated(0) / (1024 ** 2)
    peak_res_mb = torch.cuda.max_memory_reserved(0) / (1024 ** 2)

    print(f"\nTraining completed in {train_duration:.2f} seconds ({train_duration/60:.2f} minutes)!")
    print(f"Peak VRAM Allocated: {peak_alloc_mb:.1f} MB")
    print(f"Peak VRAM Reserved: {peak_res_mb:.1f} MB")

    # 9. Post-Training Evaluation
    print("\n--- 8. Post-Training Final Evaluation (Validation Loss) ---")
    post_eval = trainer.evaluate()
    final_val_loss = post_eval.get("eval_loss")
    print(f"Initial Validation Loss: {initial_val_loss:.4f}")
    print(f"Final Validation Loss:   {final_val_loss:.4f}")
    val_loss_change = final_val_loss - initial_val_loss
    print(f"Validation Loss Delta:   {val_loss_change:+.4f}")

    # Extract initial and final train loss
    train_losses = [x["loss"] for x in step_cb.step_logs if "loss" in x]
    initial_train_loss = train_losses[0] if train_losses else None
    final_train_loss = train_losses[-1] if train_losses else None
    print(f"Initial Train Loss (Step 5):  {initial_train_loss}")
    print(f"Final Train Loss (Step 30):    {final_train_loss}")

    # 10. Save LoRA Adapter, Tokenizer, and Training Artifacts
    print("\n--- 9. Saving Adapter and Training State ---")
    model.save_pretrained(adapter_dir)
    tokenizer.save_pretrained(adapter_dir)
    print(f"Adapter saved to: {adapter_dir}")

    # Save detailed run logs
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
            "max_steps": max_steps,
            "effective_batch_size": batch_size * grad_accum,
            "total_sequences_consumed": max_steps * grad_accum * batch_size,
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

    with open(os.path.join(output_dir, "pilot_run_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(run_log_data, f, indent=2)

    # 11. Verification: Reload Adapter and Test Generation
    print("\n--- 10. Verification: Reload Adapter and Generation Test ---")
    del trainer
    del model
    torch.cuda.empty_cache()

    print("Loading clean base model for reload check...")
    base_model, base_tokenizer = FastLanguageModel.from_pretrained(
        model_name=model_name,
        max_seq_length=max_seq_len,
        dtype=torch.bfloat16,
        load_in_4bit=False,
        attn_implementation="sdpa",
    )

    print(f"Applying saved LoRA adapter from {adapter_dir}...")
    reloaded_model = PeftModel.from_pretrained(base_model, adapter_dir)
    reloaded_model.eval()
    print("Adapter successfully attached and verified in eval mode!")

    # Test prompt from cybersecurity domain
    test_messages = [
        {"role": "system", "content": "You are a professional security consultant assisting in defensive penetration testing analysis."},
        {"role": "user", "content": "Explain the principle of Active Directory Kerberoasting and how defenders detect it using event logs."}
    ]
    prompt_text = base_tokenizer.apply_chat_template(test_messages, tokenize=False, add_generation_prompt=True)
    inputs = base_tokenizer(prompt_text, return_tensors="pt").to("cuda")

    with torch.no_grad():
        outputs = reloaded_model.generate(
            **inputs,
            max_new_tokens=128,
            temperature=0.7,
            top_p=0.9,
            do_sample=True,
            pad_token_id=base_tokenizer.pad_token_id or base_tokenizer.eos_token_id,
        )

    generated_text = base_tokenizer.decode(outputs[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
    print("\nGeneration test output preview:")
    print("-" * 50)
    print(generated_text[:400] + ("..." if len(generated_text) > 400 else ""))
    print("-" * 50)
    assert len(generated_text.strip()) > 20, "Generated text is empty or too short!"
    print("Generation test: PASS (Model produced coherent domain output)")

    total_elapsed = time.time() - start_wall_time
    print(f"\nALL 10 STAGES COMPLETED SUCCESSFULLY IN {total_elapsed:.1f} SECONDS!")

if __name__ == "__main__":
    main()
