"""端到端测试脚本 - 注册、登录、上传文档、问答"""

import requests
import json
import time

BASE = "http://127.0.0.1:8000/api/v1"

def test():
    print("=" * 60)
    print("RAG 知识库问答系统 - 端到端测试")
    print("=" * 60)

    # 1. 管理员登录
    print("\n[1/5] 管理员登录...")
    r = requests.post(f"{BASE}/auth/login", json={"username": "admin", "password": "123456"})
    assert r.status_code == 200, f"Login failed: {r.text}"
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"  ✅ 登录成功 (token: {token[:30]}...)")

    # 2. 上传文档
    print("\n[2/5] 上传测试文档...")
    files_to_upload = [
        ("test_data/iPhone15_产品手册.md", "iPhone15_产品手册.md"),
        ("test_data/售后政策.md", "售后政策.md"),
    ]
    doc_ids = []
    for path, name in files_to_upload:
        with open(path, "rb") as f:
            r = requests.post(
                f"{BASE}/admin/documents/upload",
                headers=headers,
                files={"file": (name, f, "text/markdown")},
            )
        if r.status_code == 201:
            data = r.json()
            doc_ids.append(data["id"])
            print(f"  ✅ 上传成功: {name} (id: {data['id']})")
        else:
            print(f"  ❌ 上传失败: {name} - {r.text}")

    # 3. 等待文档处理
    print("\n[3/5] 等待文档处理...")
    for doc_id in doc_ids:
        for i in range(30):  # 最多等待 30 秒
            r = requests.get(f"{BASE}/admin/documents/{doc_id}/status", headers=headers)
            status = r.json()["status"]
            if status == "completed":
                print(f"  ✅ 文档 {doc_id[:8]}... 处理完成 ({r.json()['chunk_count']} 个分块)")
                break
            elif status == "failed":
                print(f"  ❌ 文档处理失败: {r.json().get('error_message', 'Unknown')}")
                break
            time.sleep(1)
        else:
            print(f"  ⚠️  文档处理超时 (当前状态: {status})")

    # 4. 创建会话 & 问答测试
    print("\n[4/5] 创建会话并测试问答...")
    r = requests.post(f"{BASE}/sessions", headers=headers, json={"title": "测试会话"})
    session_id = r.json()["id"]
    print(f"  ✅ 会话创建: {session_id[:8]}...")

    # 测试问题列表
    questions = [
        "iPhone 15 Pro Max 的电池容量是多少？",
        "iPhone 15 支持快充吗？充电速度如何？",
        "退货流程是怎样的？",
        "iPhone 15 有哪些颜色可选？",
    ]

    for q in questions:
        print(f"\n  提问: {q}")
        r = requests.post(
            f"{BASE}/sessions/{session_id}/chat",
            headers=headers,
            json={"question": q},
            stream=True,
            timeout=60,
        )

        answer = ""
        citations = []
        for line in r.iter_lines():
            if not line:
                continue
            line = line.decode("utf-8")
            if line.startswith("data: "):
                data = json.loads(line[6:])
                if "content" in data:
                    answer += data["content"]
                if "chunk_text" in data:
                    citations.append(data)

        # 打印结果
        preview = answer[:120].replace("\n", " ")
        print(f"  回答: {preview}...")
        print(f"  引用: {len(citations)} 个来源")
        if citations:
            for c in citations[:2]:
                print(f"    - [{c.get('index')}] {c.get('document_name', 'N/A')}: {c.get('chunk_text', '')[:80]}...")

    # 5. 统计验证
    print(f"\n[5/5] 系统统计...")
    r = requests.get(f"{BASE}/admin/stats", headers=headers)
    stats = r.json()
    print(f"  ✅ 文档总数: {stats['total_documents']}")
    print(f"  ✅ 分块总数: {stats['total_chunks']}")
    print(f"  ✅ 已完成: {stats['documents_by_status'].get('completed', 0)}")

    print("\n" + "=" * 60)
    print("✅ 端到端测试全部完成！")
    print("=" * 60)


if __name__ == "__main__":
    import os
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    test()
