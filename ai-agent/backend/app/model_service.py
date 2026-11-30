"""Persistent model loader and inference service for fine-tuned Qwen3-0.6B + LoRA."""

from __future__ import annotations

import hashlib
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from app.config import (
    ADAPTER_PATH,
    BASE_MODEL_NAME,
    EXPECTED_ADAPTER_SHA256,
)


class ModelService:
    """Thread-safe singleton managing the loaded PyTorch/PEFT model."""

    _instance: Optional["ModelService"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "ModelService":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = None
        self.tokenizer = None
        self.is_loaded = False
        self.adapter_verified = False
        self.adapter_sha256 = ""
        self.model_lock = threading.Lock()
        self._initialized = True

    def verify_adapter_checksum(self) -> Tuple[bool, str]:
        safetensors_path = ADAPTER_PATH / "adapter_model.safetensors"
        if not safetensors_path.exists():
            return False, "Adapter safetensors not found"

        hasher = hashlib.sha256()
        with open(safetensors_path, "rb") as f:
            while chunk := f.read(1024 * 1024):
                hasher.update(chunk)

        digest = hasher.hexdigest().upper()
        self.adapter_sha256 = digest
        self.adapter_verified = (digest == EXPECTED_ADAPTER_SHA256)
        return self.adapter_verified, digest

    def load_model(self) -> Dict[str, Any]:
        with self.model_lock:
            if self.is_loaded:
                return {"status": "already_loaded", "device": self.device}

            is_valid, digest = self.verify_adapter_checksum()
            if not is_valid:
                raise ValueError(f"Adapter checksum verification failed! Expected {EXPECTED_ADAPTER_SHA256}, got {digest}")

            print(f"Loading Base Model: {BASE_MODEL_NAME} on {self.device}...")
            self.tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_NAME, trust_remote_code=True)
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token

            base_model = AutoModelForCausalLM.from_pretrained(
                BASE_MODEL_NAME,
                dtype=torch.bfloat16 if self.device == "cuda" else torch.float32,
                device_map="auto" if self.device == "cuda" else None,
                trust_remote_code=True,
            )

            print(f"Attaching LoRA Adapter from {ADAPTER_PATH}...")
            self.model = PeftModel.from_pretrained(base_model, str(ADAPTER_PATH))
            self.model.eval()
            self.is_loaded = True
            print("Fine-tuned model successfully loaded and ready for inference.")

            return {"status": "loaded", "device": self.device, "sha256": digest}

    def format_chat_messages(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> str:
        """Format dialogue using the Qwen3 tokenizer chat template with optional tools."""
        if not self.is_loaded or self.tokenizer is None:
            self.load_model()

        formatted_msgs = []
        if system_prompt:
            formatted_msgs.append({"role": "system", "content": system_prompt})
        elif not any(m.get("role") == "system" for m in messages):
            formatted_msgs.append({
                "role": "system",
                "content": "You are a professional AI cybersecurity assistant specializing in vulnerability assessment, penetration testing, and secure code review."
            })

        for m in messages:
            msg_dict = {"role": m["role"], "content": m.get("content") or ""}
            if "tool_calls" in m and m["tool_calls"]:
                msg_dict["tool_calls"] = m["tool_calls"]
            if "name" in m and m["name"]:
                msg_dict["name"] = m["name"]
            formatted_msgs.append(msg_dict)

        try:
            return self.tokenizer.apply_chat_template(
                formatted_msgs,
                tools=tools,
                tokenize=False,
                add_generation_prompt=True,
            )
        except Exception:
            # Fallback format if template fails
            text = ""
            for m in formatted_msgs:
                text += f"<|im_start|>{m['role']}\n{m.get('content') or ''}<|im_end|>\n"
            text += "<|im_start|>assistant\n"
            return text

    def generate(
        self,
        prompt: str,
        max_new_tokens: int = 512,
        temperature: float = 0.0,
    ) -> Tuple[str, float, int, int]:
        if not self.is_loaded or self.model is None or self.tokenizer is None:
            self.load_model()

        t0 = time.perf_counter()
        with self.model_lock:
            inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
            input_token_count = int(inputs.input_ids.shape[1])
            with torch.no_grad():
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=max_new_tokens,
                    do_sample=temperature > 0.0,
                    temperature=temperature if temperature > 0.0 else None,
                    pad_token_id=self.tokenizer.pad_token_id or self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id,
                )
            generated_tokens = outputs[0][inputs.input_ids.shape[1]:]
            output_token_count = int(len(generated_tokens))
            result_text = self.tokenizer.decode(generated_tokens, skip_special_tokens=True)

        latency_ms = (time.perf_counter() - t0) * 1000
        return result_text.strip(), round(latency_ms, 2), input_token_count, output_token_count

    def get_status(self) -> Dict[str, Any]:
        vram_alloc = 0.0
        vram_res = 0.0
        if torch.cuda.is_available():
            vram_alloc = round(torch.cuda.memory_allocated() / (1024 * 1024), 2)
            vram_res = round(torch.cuda.memory_reserved() / (1024 * 1024), 2)

        if not self.adapter_sha256:
            self.verify_adapter_checksum()

        return {
            "base_model": BASE_MODEL_NAME,
            "adapter_path": str(ADAPTER_PATH),
            "adapter_loaded": self.is_loaded,
            "adapter_verified": self.adapter_verified,
            "adapter_sha256": self.adapter_sha256,
            "device": self.device,
            "precision": "bfloat16",
            "attention": "sdpa",
            "context_length": 8192,
            "gpu_available": torch.cuda.is_available(),
            "vram_allocated_mb": vram_alloc,
            "vram_reserved_mb": vram_res,
        }
