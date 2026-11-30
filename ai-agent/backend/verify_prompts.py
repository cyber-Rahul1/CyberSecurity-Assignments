import urllib.request
import json
import time

PROMPTS = [
    "Hi",
    "Explain SQL injection.",
    "What is AS-REP roasting?"
]

def test_prompts():
    print("==================================================")
    print("TESTING 3 AGENT PROMPTS AGAINST RESTARTED BACKEND")
    print("==================================================")
    
    for idx, prompt in enumerate(PROMPTS, 1):
        print(f"\n--- [Test {idx}/3] Prompt: '{prompt}' ---")
        t0 = time.time()
        payload = {
            "messages": [{"role": "user", "content": prompt}],
            "use_rag": True,
            "max_tokens": 256,
            "temperature": 0.0
        }
        req = urllib.request.Request(
            "http://127.0.0.1:8000/api/agent/chat",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"}
        )
        
        with urllib.request.urlopen(req) as resp:
            elapsed = time.time() - t0
            data = json.loads(resp.read().decode())
            print(f"Status Code: {resp.status}")
            print(f"HTTP Latency: {elapsed:.2f}s")
            print(f"Model Inference Latency: {data.get('inference_latency_ms')} ms")
            print(f"RAG Triggered: {data.get('rag_triggered')}")
            print(f"Detected Intent: {data.get('intent')}")
            print(f"Retrieved Chunks: {len(data.get('references', []))}")
            if data.get('references'):
                for r in data['references']:
                    print(f"  - Chunk: {r['chunk_id']} (Score: {r['score']})")
            print(f"Response Preview:\n{data.get('response')[:250]}...\n")
            
            assert resp.status == 200
            assert len(data.get('response', '').strip()) > 0
            
    print("\nALL 3 PROMPTS RETURNED SUCCESSFUL VALID MODEL RESPONSES!")

if __name__ == "__main__":
    test_prompts()
