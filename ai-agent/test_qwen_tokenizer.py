from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")

messages = [
    {"role": "user", "content": "Explain SQL injection."},
    {
        "role": "assistant",
        "content": "SQL injection occurs when untrusted input is interpreted as SQL code."
    }
]

encoded = tokenizer.apply_chat_template(
    messages,
    tokenize=True,
    add_generation_prompt=False,
    return_dict=True
)

token_ids = encoded["input_ids"]

print("Tokenizer:", tokenizer.__class__.__name__)
print("Vocabulary size:", len(tokenizer))
print("Chat template available:", bool(tokenizer.chat_template))
print("Actual token count:", len(token_ids))
print("Attention mask length:", len(encoded["attention_mask"]))
print("Test:", "PASSED" if len(token_ids) > 0 else "FAILED")