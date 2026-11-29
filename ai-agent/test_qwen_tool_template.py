from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")

messages = [
    {
        "role": "user",
        "content": "Find injection challenges."
    },
    {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "type": "function",
                "function": {
                    "name": "search_challenges",
                    "arguments": {
                        "category": "Injection"
                    }
                }
            }
        ]
    },
    {
        "role": "tool",
        "name": "search_challenges",
        "content": "Found 14 injection challenges."
    },
    {
        "role": "assistant",
        "content": "I found 14 injection challenges."
    }
]

rendered = tokenizer.apply_chat_template(
    messages,
    tokenize=False,
    add_generation_prompt=False
)

encoded = tokenizer.apply_chat_template(
    messages,
    tokenize=True,
    add_generation_prompt=False,
    return_dict=True
)

token_ids = encoded["input_ids"]

print("Rendered conversation:\n")
print(rendered)

print("\n--- Validation ---")
print("Tool call present:", "<tool_call>" in rendered)
print("Tool response present:", "<tool_response>" in rendered)
print("Function name present:", "search_challenges" in rendered)
print("Actual token count:", len(token_ids))
print("Direct token count:", len(tokenizer.encode(rendered, add_special_tokens=False)))

assert "<tool_call>" in rendered
assert "<tool_response>" in rendered
assert "search_challenges" in rendered
assert len(token_ids) == len(tokenizer.encode(rendered, add_special_tokens=False))

print("\nTool-call tokenizer test: PASSED")
