import json

with open('ai-agent/data/validation/stratified_30_eval.jsonl', 'r', encoding='utf-8') as f:
    for i, line in enumerate(f):
        item = json.loads(line)
        u_len = len(item.get('user_content', ''))
        a_len = len(item.get('assistant_content', ''))
        total_tokens_approx = (u_len + a_len) // 4
        print(f"Item {i:02d}: {item['example_id'][:35]} | cat={item.get('eval_category')} | u_chars={u_len} | a_chars={a_len} | est_tokens={total_tokens_approx}")
