# Local BF16 Training Pilot Report (Qwen/Qwen3-0.6B)

**Execution Date**: 2026-11-28  
**Target Device**: Local NVIDIA GeForce RTX 3050 Laptop GPU (4 GB VRAM)  
**Host Environment**: Windows 11, Dedicated Virtualenv (`ai-agent/.venv-training`)  
**Precision**: Native BF16 (`torch.bfloat16`, `load_in_4bit=False`, `fp16=False`)  
**Attention**: PyTorch SDPA (`attn_implementation="sdpa"`, FlashAttention disabled)  
**Fine-Tuning Framework**: Unsloth LoRA (`r=8`, `lora_alpha=16`, `gradient_checkpointing="unsloth"`)  

---

## 1. Executive Summary

A controlled, strictly reproducible 30-optimizer-step training pilot was executed on the local NVIDIA RTX 3050 Laptop GPU. The run consumed 240 distinct training sequences (`batch_size=1`, `gradient_accumulation_steps=8`, `max_steps=30`) prepared at sequence length 1024, without quantization or cloud offload.

### Core Metrics

| Metric | Pre-Training Baseline | Post-Pilot Final | Delta |
|---|---|---|---|
| **Validation Loss** | **2.7494** | **1.4205** | **-1.3289 (-48.3%)** |
| **Training Loss** | 2.3632 (Step 5) | 1.4122 (Step 30) | -0.9510 (-40.2%) |
| **Peak VRAM Allocated** | 1,187.5 MB | 1,473.8 MB | Safe margin (< 36% of 4 GB) |
| **Peak VRAM Reserved** | 1,666.0 MB | 1,666.0 MB | ~40.7% of total 4,095.5 MB |
| **Training Duration** | — | **103.23 s (~1.72 min)** | 2.34 samples/sec |
| **Adapter Reload Check** | — | **PASS** | Valid domain generation test |

---

## 2. Hardware and Software Specifications

- **GPU**: NVIDIA GeForce RTX 3050 Laptop GPU
  - Total VRAM: 4,095.5 MB
  - Compute Capability: 8.6 (Ampere architecture, native BF16 supported without software emulation)
- **PyTorch**: `2.14.1+cu130`
- **CUDA Toolkit**: 13.0
- **Triton**: `3.9.0` (triton-windows)
- **Unsloth**: `2026.11.12`
- **Transformers**: `5.17.0`
- **PEFT**: `0.22.0`
- **TRL**: `1.15.0`
- **Python**: 3.13.1 64-bit

---

## 3. Dataset Configuration & Distribution

The pilot utilized the validated `data/pilot_1024/` split, constructed with deterministic seed 42 and candidate search limits (max 300 candidates per category). Atomic message boundary preservation was strictly enforced (no messages cut internally, tool call/response turns kept paired):

| Dataset Split | Records | Exploitation | Knowledge / Reasoning | Tool-Call Replay | Ratio (Exp / Rea / Tool) |
|---|---|---|---|---|---|
| **Train** (`train.jsonl`) | **240** | 144 (60.0%) | 48 (20.0%) | 48 (20.0%) | **60.0% / 20.0% / 20.0%** |
| **Validation** (`validation.jsonl`) | **24** | 14 (58.3%) | 5 (20.8%) | 5 (20.8%) | **58.3% / 20.8% / 20.8%** |

- **Token Lengths**: Min = 51 tokens, Max = 1,024 tokens.
- **Train / Validation Overlap**: 0 examples (zero contamination).
- **Provenance**: 100% of records retain complete source IDs and segmentation tracking.

---

## 4. Hyperparameters & Optimizer Progression

```json
{
  "model_name": "Qwen/Qwen3-0.6B",
  "precision": "bfloat16",
  "attention": "sdpa",
  "max_seq_length": 1024,
  "lora_rank": 8,
  "lora_alpha": 16,
  "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
  "trainable_parameters": 5046272,
  "trainable_percentage": "0.8466%",
  "per_device_train_batch_size": 1,
  "gradient_accumulation_steps": 8,
  "effective_batch_size": 8,
  "max_steps": 30,
  "learning_rate": 2e-4,
  "lr_scheduler": "cosine",
  "warmup_steps": 3,
  "weight_decay": 0.01,
  "seed": 42
}
```

### Step-by-Step Training Log

| Step | Epoch | Training Loss | Grad Norm | Learning Rate | VRAM Allocated | VRAM Reserved |
|---|---|---|---|---|---|---|
| **0** (Pre-eval) | 0.00 | — | — | — | 1,187.5 MB | 1,666.0 MB |
| **5** | 0.17 | 2.3632 | 1.3991 | 1.99e-4 | 1,234.3 MB | 1,498.0 MB |
| **10** | 0.33 | 1.7259 | 0.6199 | 1.77e-4 | 1,234.3 MB | 1,498.0 MB |
| **15** | 0.50 | 1.6425 | 0.7528 | 1.29e-4 | 1,234.3 MB | 1,498.0 MB |
| **20** | 0.67 | 1.4910 | 0.5353 | 7.13e-5 | 1,234.3 MB | 1,498.0 MB |
| **25** | 0.83 | 1.3883 | 0.5653 | 2.34e-5 | 1,234.3 MB | 1,498.0 MB |
| **30** | 1.00 | 1.4122 | 0.6508 | 6.76e-7 | 1,234.3 MB | 1,498.0 MB |

---

## 5. Artifact Verification & Reload Test

1. **Saved Artifacts**:
   - Adapter directory: `ai-agent/outputs/pilot_qwen3_06b_bf16_lora/pilot_adapter/`
   - Files generated: `adapter_config.json`, `adapter_model.safetensors`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `added_tokens.json`.
   - Metrics file: `ai-agent/outputs/pilot_qwen3_06b_bf16_lora/pilot_run_metrics.json`.
2. **Reload & Inference Verification**:
   - The trainer and original model were unloaded and GPU memory cleared (`torch.cuda.empty_cache()`).
   - A clean base `Qwen/Qwen3-0.6B` model was instantiated in native BF16 with SDPA.
   - The saved LoRA adapter was loaded via `PeftModel.from_pretrained`.
   - **Generation Prompt**: Active Directory Kerberoasting explanation and defensive detection.
   - **Result**: Successfully generated structured cybersecurity analysis (`Thought: I need to explain the principle of Active Directory Kerberoasting and how defenders detect it using event logs...`).
   - Reload test status: **PASS**.

---

## 6. Stability & Hardware Assessment for Full Training

- **VRAM Headroom**: Peak allocated memory was 1,473.8 MB (~36.0% of total 4 GB). The system operated completely within dedicated VRAM without paging-file spillover or shared GPU memory usage.
- **Thermal & Throughput**: 30 steps (240 sequences of up to 1024 tokens) executed in 103 seconds (~2.34 sequences/sec).
- **Stability**: Zero CUDA out-of-memory errors, zero NaN/infinite losses, and smooth gradient norms throughout.
- **Full Training Viability**: A full training run (e.g., 1–2 epochs across the full balanced dataset at sequence length 1024) is fully viable on this local RTX 3050 GPU under these exact settings.
