import json, os, time, torch
from transformers import AutoTokenizer, AutoModelForCausalLM

eval_path = 'ai-agent/data/evaluation/evaluation.jsonl'
baseline_out_path = 'ai-agent/reports/baseline_qwen3_06b_eval.json'
os.makedirs('ai-agent/reports', exist_ok=True)

print('Loading base Qwen3-0.6B in native BF16 for baseline evaluation...')
model_id = 'Qwen/Qwen3-0.6B'
tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(
    model_id,
    dtype=torch.bfloat16,
    attn_implementation='sdpa',
    device_map='cuda',
)
model.eval()

eval_items = []
with open(eval_path, 'r', encoding='utf-8') as f:
    for line in f:
        eval_items.append(json.loads(line))

print(f'Total evaluation items: {len(eval_items)}')

results = []
start_t = time.time()
with torch.no_grad():
    for idx, item in enumerate(eval_items):
        msgs = item.get('messages', [])
        prompt_msgs = [m for m in msgs[:-1]]
        gt_assistant = msgs[-1].get('content', '') if msgs and msgs[-1].get('role') == 'assistant' else ''
        category = item.get('source_dataset', 'general')
        
        prompt_text = tokenizer.apply_chat_template(prompt_msgs, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt_text, return_tensors='pt').to('cuda')
        
        output_ids = model.generate(
            **inputs,
            max_new_tokens=96,
            do_sample=False,
            pad_token_id=tokenizer.eos_token_id
        )
        gen_tokens = output_ids[0][inputs['input_ids'].shape[1]:]
        pred_text = tokenizer.decode(gen_tokens, skip_special_tokens=True).strip()
        
        chars_to_strip = '`.,:;()"\''
        gt_words = [w.strip(chars_to_strip).lower() for w in gt_assistant.split() if len(w) > 3]
        matches = [w for w in set(gt_words) if w in pred_text.lower()]
        keyword_recall = len(matches) / len(set(gt_words)) if gt_words else 0
        
        results.append({
            'index': idx,
            'category': category,
            'example_id': item.get('example_id'),
            'prompt_last': prompt_msgs[-1].get('content', '')[:120],
            'ground_truth': gt_assistant,
            'prediction': pred_text,
            'keyword_recall': keyword_recall
        })

elapsed = time.time() - start_t
avg_recall = sum(r['keyword_recall'] for r in results) / len(results) if results else 0

eval_summary = {
    'model': 'Qwen/Qwen3-0.6B (Base)',
    'precision': 'BF16 (native)',
    'attention': 'SDPA',
    'total_samples': len(results),
    'average_keyword_recall': avg_recall,
    'elapsed_seconds': elapsed,
    'samples_per_second': len(results) / elapsed if elapsed > 0 else 0,
    'results': results
}

with open(baseline_out_path, 'w', encoding='utf-8') as f:
    json.dump(eval_summary, f, indent=2)

print(f'Real Baseline evaluation complete in {elapsed:.2f}s!')
print(f'Average Keyword Recall: {avg_recall*100:.2f}% across {len(results)} items')
