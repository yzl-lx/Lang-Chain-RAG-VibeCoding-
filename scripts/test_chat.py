"""测试 RAG 问答"""
import requests, json

BASE = "http://127.0.0.1:8000/api/v1"

r = requests.post(f"{BASE}/auth/login", json={"username": "admin", "password": "123456"})
token = r.json()["access_token"]
h = {"Authorization": f"Bearer {token}"}

r = requests.post(f"{BASE}/sessions", headers=h, json={"title": "RAG测试"})
sid = r.json()["id"]
print(f"Session: {sid}")

questions = [
    "iPhone 15 Pro Max 的电池容量是多少？",
    "退货流程是什么？需要多久能退款？",
]

for q in questions:
    print(f"\n{'='*50}")
    print(f"提问: {q}")
    print(f"{'='*50}")

    r = requests.post(
        f"{BASE}/sessions/{sid}/chat",
        headers=h,
        json={"question": q},
        stream=True,
        timeout=120,
    )

    for line in r.iter_lines(decode_unicode=True):
        if not line:
            continue
        if line.startswith("data: "):
            try:
                data = json.loads(line[6:])
                if "content" in data:
                    print(data["content"], end="", flush=True)
                elif "document_name" in data:
                    print(f"\n[来源 {data['index']}] {data['document_name']}")
                    print(f"    {data['chunk_text'][:150]}...")
            except json.JSONDecodeError:
                pass

    print()
