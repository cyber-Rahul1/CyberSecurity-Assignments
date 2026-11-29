import os
import gc
import json
import time
import math
import torch
from unsloth import FastLanguageModel

def run_context_test(target_seq_len, candidate_record, device_name):
    print("\n" + "=" * 65)
    print(f"TESTING TARGET CONTEXT LENGTH: {target_seq_len}")
    print("=" * 65)
    
    example_id = candidate_record.get("example_id")
    source_ds = candidate_record.get("source_dataset")
    messages = candidate_record.get("messages", [])
    tools = candidate_record.get("tools") or None
    
    print(f"Candidate: {example_id} ({source_ds})")
    print(f"Messages count: {len(messages)}")
    
    # 1. Clean GPU State before loading model
    gc.collect()
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats(0)
    
    initial_alloc = torch.cuda.memory_allocated(0) / (1024 ** 2)
    initial_free = torch.cuda.mem_get_info(0)[0] / (1024 ** 2)
    print(f"Initial VRAM Free: {initial_free:.1f} MB (Allocated: {initial_alloc:.1f} MB)")
    
    result = {
        "target_seq_len": target_seq_len,
        "example_id": example_id,
        "source_dataset": source_ds,
        "actual_tokens": None,
        "forward_pass": False,
        "backward_pass": False,
        "loss": None,
        "finite_gradients": False,
        "peak_vram_allocated_mb": None,
        "peak_vram_reserved_mb": None,
        "execution_time_seconds": None,
        "error": None,
        "status": "FAILED"
    }

    try:
        t0 = time.time()
        print(f"Loading Qwen/Qwen3-0.6B with max_seq_length={target_seq_len}...")
        model, tokenizer = FastLanguageModel.from_pretrained(
            model_name="Qwen/Qwen3-0.6B",
            max_seq_length=target_seq_len,
            dtype=torch.bfloat16,
            load_in_4bit=False,
            attn_implementation="sdpa",
        )
        
        # Verify attention implementation
        assert getattr(model.config, "_attn_implementation", "sdpa") == "sdpa"
        
        # LoRA config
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
        model.train()
        
        # Format candidate text
        formatted_text = tokenizer.apply_chat_template(
            messages,
            tools=tools,
            tokenize=False,
            add_generation_prompt=False
        )
        
        inputs = tokenizer(
            formatted_text,
            return_tensors="pt",
            max_length=target_seq_len,
            truncation=True
        )
        
        input_ids = inputs["input_ids"].to("cuda")
        attention_mask = inputs["attention_mask"].to("cuda")
        labels = input_ids.clone()
        
        actual_tokens = input_ids.shape[1]
        result["actual_tokens"] = actual_tokens
        print(f"Tokenized sequence shape: {input_ids.shape} ({actual_tokens} tokens)")
        
        # Forward pass
        print("Executing forward pass with gradient checkpointing...")
        fwd_start = time.time()
        outputs = model(
            input_ids=input_ids,
            attention_mask=attention_mask,
            labels=labels
        )
        loss = outputs.loss
        fwd_time = time.time() - fwd_start
        print(f"Forward pass completed in {fwd_time:.2f}s! Loss: {loss.item():.4f}")
        
        assert loss is not None and not math.isnan(loss.item()) and not math.isinf(loss.item()), "Non-finite loss!"
        result["forward_pass"] = True
        result["loss"] = round(loss.item(), 4)
        
        # Backward pass
        print("Executing backward pass...")
        bwd_start = time.time()
        loss.backward()
        bwd_time = time.time() - bwd_start
        print(f"Backward pass completed in {bwd_time:.2f}s!")
        result["backward_pass"] = True
        
        # Check gradients
        finite_grads = True
        grad_count = 0
        for name, param in model.named_parameters():
            if param.requires_grad:
                if param.grad is not None:
                    grad_count += 1
                    if torch.isnan(param.grad).any() or torch.isinf(param.grad).any():
                        finite_grads = False
                        break
                else:
                    finite_grads = False
                    break
                    
        print(f"Trainable parameters with finite gradients: {grad_count} (finite: {finite_grads})")
        assert finite_grads, "Gradients are not finite or missing!"
        result["finite_gradients"] = True
        
        total_time = time.time() - t0
        peak_alloc = torch.cuda.max_memory_allocated(0) / (1024 ** 2)
        peak_res = torch.cuda.max_memory_reserved(0) / (1024 ** 2)
        
        result["peak_vram_allocated_mb"] = round(peak_alloc, 1)
        result["peak_vram_reserved_mb"] = round(peak_res, 1)
        result["execution_time_seconds"] = round(total_time, 2)
        result["status"] = "PASS"
        
        print(f"SUCCESS: Peak Allocated: {peak_alloc:.1f} MB, Peak Reserved: {peak_res:.1f} MB (Total time: {total_time:.2f}s)")
        
    except torch.cuda.OutOfMemoryError as oom:
        print(f"\n[ERROR] CUDA Out of Memory at context length {target_seq_len}!")
        result["error"] = "CUDA Out of Memory"
        result["status"] = "OOM_FAIL"
        peak_alloc = torch.cuda.max_memory_allocated(0) / (1024 ** 2)
        peak_res = torch.cuda.max_memory_reserved(0) / (1024 ** 2)
        result["peak_vram_allocated_mb"] = round(peak_alloc, 1)
        result["peak_vram_reserved_mb"] = round(peak_res, 1)
    except Exception as e:
        print(f"\n[ERROR] Test failed at context length {target_seq_len}: {e}")
        result["error"] = str(e)
        result["status"] = "ERROR_FAIL"
    finally:
        # Cleanup
        try:
            del outputs
            del loss
            del inputs
            del input_ids
            del attention_mask
            del labels
        except: pass
        try:
            del model
            del tokenizer
        except: pass
        gc.collect()
        torch.cuda.empty_cache()
        
    return result

def main():
    print("=" * 65)
    print("CONTEXT LENGTH FEASIBILITY BENCHMARK (2048, 4096, 8192)")
    print("Device: NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM)")
    print("=" * 65)
    
    assert torch.cuda.is_available() and torch.cuda.is_bf16_supported()
    device_name = torch.cuda.get_device_name(0)
    
    # Select candidate records from train_ready_8192
    candidates_by_len = {}
    with open("ai-agent/data/train_ready_8192/train.jsonl", "r", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            t_cnt = d.get("token_count", 0)
            if 2048 not in candidates_by_len and 1950 <= t_cnt <= 2048:
                candidates_by_len[2048] = d
            elif 4096 not in candidates_by_len and 3900 <= t_cnt <= 4096:
                candidates_by_len[4096] = d
            elif 8192 not in candidates_by_len and 7800 <= t_cnt <= 8192:
                candidates_by_len[8192] = d
            if len(candidates_by_len) == 3:
                break
                
    print(f"Selected candidates:")
    for l, c in sorted(candidates_by_len.items()):
        print(f"  {l}: {c.get('example_id')} ({c.get('token_count')} tokens, {c.get('source_dataset')})")
        
    results = []
    
    # Include 1024 baseline from the pilot
    baseline_1024 = {
        "target_seq_len": 1024,
        "example_id": "pilot_baseline (train.jsonl)",
        "source_dataset": "balanced_pilot",
        "actual_tokens": 1024,
        "forward_pass": True,
        "backward_pass": True,
        "loss": 2.3632,
        "finite_gradients": True,
        "peak_vram_allocated_mb": 1473.8,
        "peak_vram_reserved_mb": 1666.0,
        "execution_time_seconds": 3.44,
        "error": None,
        "status": "PASS (Baseline)"
    }
    results.append(baseline_1024)
    
    for seq_len in [2048, 4096, 8192]:
        res = run_context_test(seq_len, candidates_by_len[seq_len], device_name)
        results.append(res)
        
        # If OOM or severe failure, note whether we continue
        if res["status"] != "PASS":
            print(f"Context length {seq_len} failed ({res['status']}).")
            # If 2048 or 4096 OOMs, 8192 will definitely OOM, but let us verify if CUDA recovers
            if not torch.cuda.is_available():
                print("CUDA environment cannot be recovered. Halting remaining tests.")
                break

    # Save results json
    os.makedirs("ai-agent/reports", exist_ok=True)
    with open("ai-agent/reports/context_feasibility_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
        
    print("\n" + "=" * 65)
    print("FEASIBILITY TEST COMPLETED")
    print("=" * 65)
    for r in results:
        print(f"Length {r['target_seq_len']:>4} | Actual: {str(r['actual_tokens']):>4} | Fwd: {str(r['forward_pass']):<5} | Bwd: {str(r['backward_pass']):<5} | Loss: {str(r['loss']):<6} | Peak Alloc: {str(r['peak_vram_allocated_mb']):>6}MB | Status: {r['status']}")

if __name__ == "__main__":
    main()
