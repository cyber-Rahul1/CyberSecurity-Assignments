"""Development subset evaluation for tuning RAG intent router & thresholds."""

import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.rag.enhanced_rag import EnhancedRAGPipeline

dev_queries = [
    # 1. Cybersecurity Knowledge (should retrieve)
    {"q": "Explain how AS-REP roasting works with Kerberos preauth", "expected": True, "type": "cyber_knowledge"},
    {"q": "What is Kerberoasting SPN attack?", "expected": True, "type": "cyber_knowledge"},
    # 2. Pentest Tools (should retrieve)
    {"q": "How to execute an nmap port scan with service detection", "expected": True, "type": "pentest_tool"},
    # 3. OWASP Juice Shop Challenges (should retrieve)
    {"q": "Where is the score board challenge located in Juice Shop?", "expected": True, "type": "juice_shop"},
    {"q": "How to download acquisitions.md from ftp in Juice Shop?", "expected": True, "type": "juice_shop"},
    # 4. Generic Programming (should NOT retrieve)
    {"q": "Write a python function to compute fibonacci numbers", "expected": False, "type": "generic_code"},
    {"q": "How do I reverse a string in JavaScript?", "expected": False, "type": "generic_code"},
    # 5. Generic Tool-Calling Tasks (should NOT retrieve)
    {"q": "Check the flight status from New York to London on British Airways", "expected": False, "type": "generic_tool"},
    {"q": "Calculate total cost with 15 percent tip for a 50 dollar dinner", "expected": False, "type": "generic_tool"},
    {"q": "Show me the movie showtimes for tonight in downtown cinema", "expected": False, "type": "generic_tool"},
]

pipeline = EnhancedRAGPipeline(min_relevance_score=3.0, top_k=2)

t0 = time.perf_counter()
correct_routing = 0
total_retrieved = 0
relevant_retrieved = 0

for item in dev_queries:
    res = pipeline.retrieve(item["q"])
    has_res = len(res) > 0
    total_retrieved += len(res)
    
    if item["expected"] == has_res:
        correct_routing += 1
    if item["expected"] and has_res:
        relevant_retrieved += len(res)
        
    print(f"[{item['type']:15s}] Expected={item['expected']} Got={has_res} ({len(res)} docs) | Q: {item['q'][:50]}")

latency_ms = (time.perf_counter() - t0) * 1000 / len(dev_queries)

routing_accuracy = correct_routing / len(dev_queries)
precision = (relevant_retrieved / total_retrieved) if total_retrieved > 0 else 1.0
recall = (relevant_retrieved / (5 * 2))  # 5 positive queries * top_k=2 = 10 potential docs

print("\n--- DEVELOPMENT EVALUATION RESULTS ---")
print(f"Routing Accuracy: {routing_accuracy*100:.1f}% ({correct_routing}/{len(dev_queries)})")
print(f"Dev Precision@2:  {precision*100:.1f}% ({relevant_retrieved}/{total_retrieved})")
print(f"Dev Recall@2:     {recall*100:.1f}% ({relevant_retrieved}/10)")
print(f"Avg Latency:      {latency_ms:.2f} ms per query")
