import sys
import os
from pathlib import Path

# Setup paths
repo_root = Path(__file__).resolve().parent.parent.parent
backend_dir = repo_root / "ai-agent" / "backend"
sys.path.insert(0, str(backend_dir))
sys.path.insert(0, str(repo_root / "ai-agent"))

from fastapi.testclient import TestClient
from app.main import app

def run_tests():
    print("Initializing FastAPI TestClient...")
    client = TestClient(app)
    
    # 1. Health check
    print("\n[1] Testing /api/health...")
    res = client.get("/api/health")
    print(f"Status: {res.status_code}, Body: {res.json()}")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    
    # 2. Model status & load
    print("\n[2] Testing /api/model/status (pre-load)...")
    res = client.get("/api/model/status")
    print(f"Status: {res.status_code}, Body: {res.json()}")
    assert res.status_code == 200
    data = res.json()
    assert data["adapter_verified"] is True
    print(f"Adapter verified with SHA-256: {data['adapter_sha256']}")

    print("\n[2b] Testing /api/model/load...")
    res_load = client.post("/api/model/load")
    print(f"Load Status: {res_load.status_code}, Body: {res_load.json()}")
    assert res_load.status_code == 200
    assert res_load.json()["success"] is True
    assert res_load.json()["status"]["adapter_loaded"] is True

    res = client.get("/api/model/status")
    assert res.json()["adapter_loaded"] is True
    print(f"Post-load VRAM: {res.json()['vram_allocated_mb']:.2f} MB")
    
    # 3. Agent tools
    print("\n[3] Testing /api/agent/tools...")
    res = client.get("/api/agent/tools")
    tools_list = res.json()
    print(f"Status: {res.status_code}, Tools count: {len(tools_list)}")
    assert res.status_code == 200
    assert len(tools_list) > 0
    
    # 4. Knowledge query
    print("\n[4] Testing /api/knowledge/query...")
    res = client.post("/api/knowledge/query", json={"query": "SQL injection in juice shop", "top_k": 2})
    print(f"Status: {res.status_code}, Found: {len(res.json()['results'])}")
    assert res.status_code == 200
    
    # 5. Lab challenges
    print("\n[5] Testing /api/lab/challenges...")
    res = client.get("/api/lab/challenges")
    challenges_list = res.json()
    print(f"Status: {res.status_code}, Challenges count: {len(challenges_list)}")
    assert res.status_code == 200
    assert len(challenges_list) >= 2
    
    # 6. Trajectories
    print("\n[6] Testing /api/trajectories...")
    res = client.get("/api/trajectories")
    trajectories = res.json()
    print(f"Status: {res.status_code}, Trajectories count: {len(trajectories)}")
    assert res.status_code == 200
    assert len(trajectories) > 0
    
    # 7. Agent runs
    print("\n[7] Testing /api/agent/runs...")
    res = client.get("/api/agent/runs")
    runs = res.json()
    print(f"Status: {res.status_code}, Active runs count: {len(runs)}")
    assert res.status_code == 200
    
    # 8. Model chat inference (Fast test)
    print("\n[8] Testing /api/agent/chat inference...")
    res = client.post("/api/agent/chat", json={
        "messages": [
            {"role": "user", "content": "Explain briefly what SQL injection is."}
        ],
        "use_rag": False,
        "temperature": 0.2,
        "max_tokens": 64
    })
    print(f"Status: {res.status_code}")
    body = res.json()
    print(f"Reply: {body['response'][:120]}...")
    print(f"Conversation ID: {body['conversation_id']}")
    print(f"Inference Latency: {body['inference_latency_ms']:.2f} ms")
    assert res.status_code == 200
    assert len(body["response"]) > 0

    print("\n=======================================================")
    print("ALL FASTAPI INTEGRATION CHECKS PASSED SUCCESSFULLY!")
    print("=======================================================")

if __name__ == "__main__":
    run_tests()
