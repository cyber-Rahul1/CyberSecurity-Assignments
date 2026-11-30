import json
import sys
from pathlib import Path

PROJECT_ROOT = Path("ai-agent").resolve()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.rag.document_loader import DocumentLoader
from agent.rag.chunker import TextChunker
from agent.rag.retriever import BM25Retriever

loader = DocumentLoader()
docs = loader.load_curated_knowledge()
chunker = TextChunker(chunk_size=120, chunk_overlap=25)
chunks = chunker.chunk_documents(docs)
retriever = BM25Retriever(chunks)

eval_items = [json.loads(line) for line in open('ai-agent/data/validation/stratified_30_eval.jsonl', encoding='utf-8')]

total_queries = len(eval_items)
total_retrieved_docs = 0
relevant_docs_count = 0
queries_with_at_least_one_relevant = 0

for i, it in enumerate(eval_items):
    res = retriever.retrieve(it['user_content'], top_k=2)
    u_text = it['user_content'].lower()
    total_retrieved_docs += len(res)
    
    query_has_rel = False
    for r in res:
        c_id = r.chunk.chunk_id
        is_rel = False
        if "nmap" in c_id and any(k in u_text for k in ["nmap", "scan", "port"]):
            is_rel = True
        elif "asrep" in c_id and any(k in u_text for k in ["as-rep", "roast", "preauth"]):
            is_rel = True
        elif "kerberoast" in c_id and any(k in u_text for k in ["kerberoast", "spn"]):
            is_rel = True
        elif "sqli" in c_id and any(k in u_text for k in ["sql", "injection", "login"]):
            is_rel = True
        elif "juice_shop" in c_id and any(k in u_text for k in ["juice", "shop", "scoreboard", "acquisitions"]):
            is_rel = True
            
        if is_rel:
            relevant_docs_count += 1
            query_has_rel = True
            
    if query_has_rel:
        queries_with_at_least_one_relevant += 1

precision_at_2 = (relevant_docs_count / total_retrieved_docs) if total_retrieved_docs > 0 else 0.0
hit_rate_at_2 = (queries_with_at_least_one_relevant / total_queries) if total_queries > 0 else 0.0

print(f"Total Queries: {total_queries}")
print(f"Total Retrieved Docs: {total_retrieved_docs}")
print(f"Total Relevant Retrieved Docs: {relevant_docs_count}")
print(f"Queries With >= 1 Relevant Doc: {queries_with_at_least_one_relevant}")
print(f"Actual Precision@2: {precision_at_2:.4f} ({precision_at_2*100:.2f}%) [{relevant_docs_count}/{total_retrieved_docs}]")
print(f"Actual Hit Rate@2: {hit_rate_at_2:.4f} ({hit_rate_at_2*100:.2f}%) [{queries_with_at_least_one_relevant}/{total_queries}]")
