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

print(f"Total knowledge chunks: {len(chunks)}")
eval_items = [json.loads(line) for line in open('ai-agent/data/validation/stratified_30_eval.jsonl', encoding='utf-8')]

irrelevant_retrieval_count = 0
relevant_retrieval_count = 0

for i, it in enumerate(eval_items):
    res = retriever.retrieve(it['user_content'], top_k=2)
    cat = it.get('eval_category')
    u_text = it['user_content'].lower()
    
    # Check if any retrieved doc is truly relevant to user_content
    top_docs = [(r.chunk.chunk_id, r.score) for r in res]
    
    # Analyze topic alignment
    has_relevant = False
    for r in res:
        c_id = r.chunk.chunk_id
        if "nmap" in c_id and ("nmap" in u_text or "scan" in u_text or "port" in u_text):
            has_relevant = True
        elif "asrep" in c_id and ("as-rep" in u_text or "roast" in u_text or "preauth" in u_text):
            has_relevant = True
        elif "kerberoast" in c_id and ("kerberoast" in u_text or "spn" in u_text):
            has_relevant = True
        elif "sqli" in c_id and ("sql" in u_text or "injection" in u_text or "login" in u_text):
            has_relevant = True
        elif "juice_shop" in c_id and ("juice" in u_text or "shop" in u_text or "scoreboard" in u_text or "acquisitions" in u_text):
            has_relevant = True

    if has_relevant:
        relevant_retrieval_count += 1
        print(f"Sample {i:02d} [{cat}] RELEVANT: {top_docs}")
    else:
        irrelevant_retrieval_count += 1
        if top_docs:
            print(f"Sample {i:02d} [{cat}] NOISY/DISTRACTOR: {top_docs} | Q: {it['user_content'][:70]}...")
        else:
            print(f"Sample {i:02d} [{cat}] EMPTY RETRIEVAL: []")

print(f"\nSummary across 30 samples: Relevant={relevant_retrieval_count}, Distractor/Irrelevant={irrelevant_retrieval_count}")
