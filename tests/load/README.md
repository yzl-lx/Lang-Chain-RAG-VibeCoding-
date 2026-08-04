# 压力测试使用说明

## 快速开始

### 1. 启动后端（Mock LLM 模式）

在项目根目录的 `.env` 文件中添加：

```env
STRESS_TEST_MOCK_LLM=true
```

然后启动后端：

```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

> **⚠️ 重要：** 必须在 `.env` 中设置 `STRESS_TEST_MOCK_LLM=true`，否则压测会真实调用百炼 API，产生费用！

### 2. 创建测试用户

```powershell
cd tests/load
python seed_test_users.py
```

这会创建 20 个测试用户（testuser1 ~ testuser20，密码统一为 test1234）。

### 3. 确保知识库中有数据

```powershell
# 如果知识库中没有文档，先用管理后台上传 test_data/ 中的文件
# 或用脚本上传：
cd scripts
python test_e2e.py
```

### 4. 启动 Locust

```powershell
cd tests/load
locust -f locustfile.py --host=http://localhost:8000
```

然后在浏览器打开 http://localhost:8089，配置：
- **Number of users**: 并发用户数（如 100）
- **Spawn rate**: 用户增长速率（如 10/秒，即 10 秒内全部上线）
- **Host**: http://localhost:8000

点击 **Start swarming** 开始压测。

---

## 五种测试场景

### 阶段一：基准测试（1 用户）

```
Number of users: 1
Spawn rate: 1
```

观察单用户的完整操作链耗时，建立性能基准。

### 阶段二：阶梯加压（10 → 50 → 100 → 200）

分批执行，每次增加用户数：

| 轮次 | Number of users | Spawn rate |
|------|----------------|------------|
| 1 | 10 | 2 |
| 2 | 50 | 5 |
| 3 | 100 | 10 |
| 4 | 200 | 10 |

观察响应时间和错误率的变化趋势，找到系统拐点。

### 阶段三：持续负载（100 人 × 5 分钟）

```
Number of users: 100
Spawn rate: 10
Run time: 300s (在 Advanced Options 中设置)
```

观察系统在持续压力下的稳定性 — 内存是否泄漏、连接是否堆积。

### 阶段四：峰值冲击（100 人同时上线）

```
Number of users: 100
Spawn rate: 100  ← 一秒内全部上线
```

模拟极端场景：所有用户同一秒发起请求。

### 阶段五：混合场景

配置同阶段三，Locust 脚本已内置用户行为权重分配：
- 80% 问答
- 15% 浏览历史
- 5% 会话管理

---

## 指标说明

| 指标 | 含义 | 正常范围 |
|------|------|---------|
| **Total Requests** | 总请求数 | 越多越好 |
| **Failures** | 失败请求数 | 0 |
| **Average (ms)** | 平均响应时间 | < 5000ms |
| **P50** | 50% 请求的响应时间 | < 3000ms |
| **P95** | 95% 请求的响应时间 | < 10000ms |
| **P99** | 99% 请求的响应时间 | < 15000ms |
| **RPS** | 每秒处理请求数 | > 10 |

### 在 Locust Web UI 中查看

- **Statistics** 标签：每个 API 的详细统计
- **Charts** 标签：实时曲线（RPS、响应时间、用户数）
- **Failures** 标签：错误详情
- **Download Data** 标签：导出 CSV 报告

---

## 目录结构

```
tests/load/
├── locustfile.py         # Locust 压测主脚本
├── seed_test_users.py    # 批量创建测试用户
└── README.md             # 本说明文档
```

## 相关配置文件

```
backend/app/config.py     # STRESS_TEST_MOCK_LLM 配置项
backend/app/api/v1/chat.py  # _mock_llm_stream() Mock 生成器
.env                      # 环境变量（STRESS_TEST_MOCK_LLM=true）
```
