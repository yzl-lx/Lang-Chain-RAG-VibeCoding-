"""删除旧文档并重新上传处理"""
import requests, time, os

os.chdir("d:/VS Code/rag-qa-system")
BASE = "http://127.0.0.1:8000/api/v1"

# Login
r = requests.post(f"{BASE}/auth/login", json={"username": "admin", "password": "123456"})
token = r.json()["access_token"]
h = {"Authorization": f"Bearer {token}"}

# Delete all existing documents
r = requests.get(f"{BASE}/admin/documents", headers=h)
for doc in r.json()["documents"]:
    print(f"Deleting {doc['filename']}...")
    requests.delete(f"{BASE}/admin/documents/{doc['id']}", headers=h)

# Re-upload
files_to_upload = [
    ("test_data/iPhone15_产品手册.md", "iPhone15_产品手册.md"),
    ("test_data/售后政策.md", "售后政策.md"),
]

for path, name in files_to_upload:
    with open(path, "rb") as f:
        r = requests.post(
            f"{BASE}/admin/documents/upload",
            headers=h,
            files={"file": (name, f, "text/markdown")},
        )
    if r.status_code == 201:
        data = r.json()
        print(f"Uploaded: {name} ({data['id'][:8]}...)")

        # Wait for processing
        for i in range(60):
            r2 = requests.get(f"{BASE}/admin/documents/{data['id']}/status", headers=h)
            status_data = r2.json()
            if status_data["status"] == "completed":
                print(f"  DONE: {status_data['chunk_count']} chunks")
                break
            elif status_data["status"] == "failed":
                print(f"  FAILED: {status_data.get('error_message', 'unknown')}")
                break
            time.sleep(1)
        else:
            print(f"  TIMEOUT: {status_data['status']}")
    else:
        print(f"Upload failed: {r.text}")

# Final stats
r = requests.get(f"{BASE}/admin/stats", headers=h)
print(f"\nFinal: {r.json()}")
