"""RAG 知识库问答系统 — Locust 压力测试脚本

模拟 100 个真实用户的行为链：登录 → 创建会话 → SSE 流式问答 → 浏览历史

使用前提：
    1. 后端已启动，且 .env 中 STRESS_TEST_MOCK_LLM=true
    2. 已运行 tests/load/seed_test_users.py 创建测试用户
    3. 知识库中已有文档（test_data/ 下的 4 个 Markdown 文件）

启动方式：
    cd tests/load
    locust -f locustfile.py --host=http://localhost:8000

然后在浏览器打开 http://localhost:8089 配置并发数和加压速率。
"""

import json
import random
import time
from locust import HttpUser, task, between, events


# ── 测试配置 ──────────────────────────────────────────────────────────────────

# 测试用户池（由 seed_test_users.py 创建）
TEST_USERS = [(f"testuser{i}", "test1234") for i in range(1, 21)]

# 测试问题库（覆盖 test_data/ 中所有文档的主题）
TEST_QUESTIONS = [
    # iPhone 相关
    "iPhone 15 Pro Max 的电池容量是多少？",
    "iPhone 15 有哪些颜色可以选？",
    "iPhone 15 Pro 用的什么芯片？",
    "iPhone 15 的摄像头像素是多少？",
    # MacBook 相关
    "MacBook Pro 2024 有几种芯片可选？",
    "MacBook Pro 的屏幕尺寸有哪些？",
    "MacBook Pro 2024 的内存最大多少？",
    # 售后政策相关
    "退货流程是怎样的？需要什么条件？",
    "七天无理由退货有什么要求？",
    "换货需要多长时间？",
    "退款多久能到账？",
    # 618 大促相关
    "618 大促什么时候开始？",
    "618 活动有哪些优惠？",
    "618 期间买贵了能退差价吗？",
    "618 活动期间的发货时效如何？",
]


# ── 辅助函数 ──────────────────────────────────────────────────────────────────

def parse_sse_stream(response, request_start_time):
    """解析 SSE 流式响应，收集完整回答和引用计数

    返回:
        (full_answer, citation_count, total_time, message_id)
        如果响应中包含 error 事件，返回 None 表示失败
    """
    full_answer = ""
    citation_count = 0
    message_id = None
    current_event = None

    # Locust 的 HttpUser 使用 requests 库，可通过 iter_lines 逐行读取流
    for line in response.iter_lines(decode_unicode=True):
        if not line:
            current_event = None
            continue

        # 解析 SSE 事件类型
        if line.startswith("event: "):
            current_event = line[7:].strip()
            continue

        if line.startswith("data: "):
            try:
                data = json.loads(line[6:])
            except json.JSONDecodeError:
                continue

            # 根据事件类型处理
            if current_event == "token" or "content" in data:
                full_answer += data.get("content", "")
            elif current_event == "citation" or "chunk_text" in data:
                citation_count += 1
            elif current_event == "done" or "message_id" in data:
                message_id = data.get("message_id")
                total_time = time.time() - request_start_time
                return (full_answer, citation_count, total_time, message_id)
            elif current_event == "error" or "error" in data:
                response.failure(f"SSE返回错误: {data.get('error', '未知错误')}")
                return None

    # 流结束了但没有收到 done 事件，视为异常
    response.failure("SSE流意外结束，未收到done事件")
    return None


# ── Locust 用户行为模型 ───────────────────────────────────────────────────────

class RAGUser(HttpUser):
    """RAG 问答系统虚拟用户

    模拟真实用户的完整操作链：
    1. 登录获取 JWT Token
    2. 根据权重执行不同行为（问答/浏览历史/会话管理）
    3. 每次操作间随机等待 8~18 秒（模拟真人阅读和思考时间）
    """

    # 用户操作间隔：模拟真人阅读回答 + 思考下一个问题的时间
    wait_time = between(8, 18)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.token = None
        self.headers = {}
        self.username = None

    def on_start(self):
        """用户启动时执行一次：登录获取 JWT Token

        从测试用户池中随机选取一个账号进行登录。
        如果登录失败，后续所有 task 将静默跳过。
        """
        username, password = random.choice(TEST_USERS)
        self.username = username

        with self.client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": password},
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                data = resp.json()
                self.token = data["access_token"]
                self.headers = {
                    "Authorization": f"Bearer {self.token}",
                    "Content-Type": "application/json",
                }
                resp.success()
            else:
                resp.failure(f"登录失败: {resp.status_code} {resp.text}")
                self.token = None

    # ── 任务 1（权重 80）：SSE 流式问答 ──────────────────────────────────────

    @task(80)
    def ask_question(self):
        """核心任务：创建一个会话并发起一次 SSE 流式问答

        完整链路：
        POST /sessions（创建会话）→ POST /sessions/{id}/chat（SSE 问答）
        """
        if not self.token:
            return

        # Step 1: 创建新会话
        create_start = time.time()
        with self.client.post(
            "/api/v1/sessions",
            json={"title": f"压测-{random.randint(1, 9999)}"},
            headers=self.headers,
            catch_response=True,
        ) as resp:
            if resp.status_code != 201:
                resp.failure(f"创建会话失败: {resp.status_code}")
                return
            session_id = resp.json().get("id")
            create_time = time.time() - create_start

        if not session_id:
            return

        # Step 2: 发送问题 → SSE 流式接收回答
        question = random.choice(TEST_QUESTIONS)
        request_start = time.time()

        with self.client.post(
            f"/api/v1/sessions/{session_id}/chat",
            json={"question": question},
            headers=self.headers,
            stream=True,
            catch_response=True,
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"SSE问答请求失败: {resp.status_code}")
                return

            # 解析 SSE 事件流
            result = parse_sse_stream(resp, request_start)
            if result is None:
                return

            full_answer, citation_count, total_time, message_id = result

            # 验证回答质量
            if len(full_answer) < 50:
                resp.failure(f"回答过短 ({len(full_answer)} 字符)")
                return
            if citation_count == 0:
                resp.failure("未返回任何引用")
                return

            # 请求成功，记录自定义指标
            resp.success()

            # 将详细指标注册到 Locust 的自定义事件（便于报告分析）
            events.request.fire(
                request_type="SSE_CHAT",
                name="chat_complete",
                response_time=total_time * 1000,  # 毫秒
                response_length=len(full_answer),
                exception=None,
                context={
                    "session_create_ms": create_time * 1000,
                    "answer_chars": len(full_answer),
                    "citations": citation_count,
                    "message_id": message_id,
                    "question": question[:50],
                },
            )

    # ── 任务 2（权重 15）：浏览历史消息 ─────────────────────────────────────

    @task(15)
    def browse_history(self):
        """浏览会话列表和历史消息（只读场景）"""
        if not self.token:
            return

        # 获取会话列表
        with self.client.get(
            "/api/v1/sessions",
            headers=self.headers,
            catch_response=True,
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"获取会话列表失败: {resp.status_code}")
                return
            sessions = resp.json().get("sessions", [])

        # 如果有历史会话，随机选一个查看消息
        if sessions:
            session_id = random.choice(sessions)["id"]
            with self.client.get(
                f"/api/v1/sessions/{session_id}/messages?limit=10",
                headers=self.headers,
                catch_response=True,
            ) as resp:
                if resp.status_code != 200:
                    resp.failure(f"获取消息失败: {resp.status_code}")
                else:
                    resp.success()

    # ── 任务 3（权重 5）：会话管理 ──────────────────────────────────────────

    @task(5)
    def manage_sessions(self):
        """创建或删除会话（写场景）"""
        if not self.token:
            return

        # 先查看当前有哪些会话
        with self.client.get(
            "/api/v1/sessions",
            headers=self.headers,
            catch_response=True,
            name="/api/v1/sessions (管理)",
        ) as resp:
            if resp.status_code != 200:
                return
            sessions = resp.json().get("sessions", [])

        # 随机选择：60% 概率删除一个旧会话，40% 概率创建新会话
        if sessions and random.random() < 0.6:
            # 删除最旧的会话（列表末尾）
            old_session = sessions[-1]
            self.client.delete(
                f"/api/v1/sessions/{old_session['id']}",
                headers=self.headers,
                name="/api/v1/sessions/{id} (删除)",
            )
        else:
            # 创建新会话
            self.client.post(
                "/api/v1/sessions",
                json={"title": f"管理-{random.randint(1, 999)}"},
                headers=self.headers,
                name="/api/v1/sessions (管理-创建)",
            )


# ── 自定义事件监听器（可选：将压测结果写入文件）──────────────────────────────

@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """压测结束时输出汇总统计"""
    stats = environment.stats
    print("\n" + "=" * 60)
    print("📊 压力测试汇总报告")
    print("=" * 60)
    print(f"总请求数:    {stats.total.num_requests}")
    print(f"失败数:      {stats.total.num_failures}")
    print(f"平均响应:    {stats.total.avg_response_time:.0f} ms")
    print(f"最小响应:    {stats.total.min_response_time:.0f} ms")
    print(f"最大响应:    {stats.total.max_response_time:.0f} ms")
    print(f"P50 响应:    {stats.total.get_response_time_percentile(0.5):.0f} ms")
    print(f"P95 响应:    {stats.total.get_response_time_percentile(0.95):.0f} ms")
    print(f"P99 响应:    {stats.total.get_response_time_percentile(0.99):.0f} ms")
    print(f"RPS (吞吐):  {stats.total.total_rps:.2f} req/s")
    print("=" * 60)
