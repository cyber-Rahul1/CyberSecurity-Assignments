import transformers
from transformers import AutoTokenizer

print("Transformers version:", transformers.__version__)

tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")

messages = [
    {"role": "user", "content": "Explain SQL injection."},
    {"role": "assistant", "content": "SQL injection occurs when untrusted input is interpreted as SQL code."}
]

rendered = tokenizer.apply_chat_template(
    messages,
    tokenize=False,
    add_generation_prompt=False
)

template_ids = tokenizer.apply_chat_template(
    messages,
    tokenize=True,
    add_generation_prompt=False
)

direct_ids = tokenizer.encode(
    rendered,
    add_special_tokens=False
)

print("\n--- Diagnostics ---")
print("Tokenizer:", tokenizer.__class__.__name__)
print("Chat template type:", type(tokenizer.chat_template).__name__)
print("Rendered chat:\n", repr(rendered))
print("Rendered character count:", len(rendered))
print("Template token result type:", type(template_ids).__name__)
print("Template token result:", repr(template_ids))
print("Template token count:", len(template_ids))
print("Direct encoding token count:", len(direct_ids))
print("Decoded direct encoding:", tokenizer.decode(direct_ids))
