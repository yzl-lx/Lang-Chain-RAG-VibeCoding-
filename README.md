# RAG 知识库问答系统

> 基于 LangChain + 通义千问 + pgvector 的企业级 RAG（检索增强生成）知识库问答系统

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-15-black.svg)](https://nextjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-blue.svg)](https://www.typescriptlang.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 项目简介

面向电商场景的企业级智能客服系统。管理员上传产品手册、售后政策等文档到知识库，系统通过 **混合检索（语义 + 关键词）+ RRF 融合** 找到最相关内容，交由 **通义千问大模型** 生成带引用的专业回答。用户通过浏览器即可进行自然语言问答。

### 核心流程

```
用户提问 → 查询重写 → 混合检索（语义 + 关键词）→ RRF 融合排序
         → 构建 Prompt（系统指令 + 检索片段 + 对话历史 + 问题）
         → 通义千问流式生成 → 带引用标注的回答 → 前端渲染
```

---

## 技术栈

### 后端

| 组件 | 技术 | 说明 |
|------|------|------|
| Web 框架 | **FastAPI** | 异步高性能、自动 OpenAPI 文档、原生 SSE 支持 |
| LLM 框架 | **LangChain 0.3** | Chain/Prompt/Retriever 统一编排 |
| 大模型 | **通义千问 qwen-plus** | 阿里云百炼平台，中文能力顶级 |
| 向量嵌入 | **text-embedding-v2** | 1536 维，中文语义效果好 |
| 数据库 | **PostgreSQL 16 + pgvector** | 业务库和向量库合一 |
| 认证 | **JWT + bcrypt** | Access Token + httpOnly Refresh Token 双令牌 |
| 异步任务 | **asyncio.create_task** | Windows 兼容的文档后台处理方案 |

### 前端

| 组件 | 技术 | 说明 |
|------|------|------|
| 全栈框架 | **Next.js 15 (App Router)** | SSR/文件路由/API 代理 |
| UI 库 | **Ant Design 5** | 企业级组件库，中文友好 |
| 状态管理 | **Zustand** | 轻量无模板代码 |
| Markdown | **react-markdown + remark-gfm** | 渲染 AI 回答中的表格、列表 |
| 语言 | **TypeScript 5** | 类型安全 |

---

## 功能特性

### 知识库管理

- 📤 **文档上传** — 支持 PDF、Word、CSV、Markdown、TXT
- ✂️ **智能分块** — 中文语义感知的递归分块（512 字符 + 64 字符重叠）
- 🔍 **混合检索** — 语义检索（余弦相似度）+ 关键词检索（jieba + ILIKE）→ RRF 融合
- 📊 **管理仪表盘** — 文档数、分块数、处理状态一目了然

### 智能问答

- 💬 **流式输出** — SSE 实时推送，首字延迟 < 1s
- 🏷️ **引用溯源** — AI 回答自动标注引用编号，点击查看原文片段
- 📝 **会话管理** — 多轮对话、历史持久化、会话标题自动生成
- 👍 **消息反馈** — 点赞/踩，用于评估 RAG 回答质量

### 企业级特性

- 🔐 **JWT 双令牌认证** — Access Token 15min + Refresh Token 7天 + 密码修改自动吊销
- 🛡️ **安全防护** — 密码 bcrypt(12轮) 哈希、SQL 参数化查询、CORS 白名单、文件类型校验
- 👥 **多用户隔离** — 每个用户独立的会话和聊天记录，切换账号自动清空数据
- 📋 **审计日志** — 记录关键操作（预留）

---

## 项目结构

```
rag-qa-system/
├── backend/                        # Python + FastAPI 后端
│   ├── app/
│   │   ├── api/v1/                 # API 路由层
│   │   │   ├── auth.py             # 认证（注册/登录/刷新/修改密码）
│   │   │   ├── chat.py             # SSE 流式问答
│   │   │   ├── sessions.py         # 会话 CRUD
│   │   │   └── admin.py            # 管理员（文档/用户/统计）
│   │   ├── core/                   # 核心配置
│   │   │   ├── database.py         # 异步 SQLAlchemy + pgvector
│   │   │   └── security.py         # JWT + bcrypt 工具
│   │   ├── models/                 # SQLAlchemy 数据模型（6 张表）
│   │   ├── schemas/                # Pydantic 请求/响应校验
│   │   ├── rag/                    # RAG 核心模块 ⭐
│   │   │   ├── loader.py           # 多格式文档加载器
│   │   │   ├── splitter.py         # 智能分块策略
│   │   │   ├── embeddings.py       # 百炼 Embedding API 封装
│   │   │   ├── vector_store.py     # pgvector 向量存储操作
│   │   │   ├── retriever.py        # 混合检索 + RRF 融合
│   │   │   ├── chain.py            # LangChain RAG Chain
│   │   │   ├── prompts.py          # Prompt 模板
│   │   │   └── citation.py         # 引用提取与标注
│   │   ├── services/               # 业务逻辑层
│   │   ├── tasks/                  # 异步任务（文档处理）
│   │   ├── main.py                 # FastAPI 入口
│   │   ├── config.py               # pydantic-settings 配置
│   │   └── dependencies.py         # 依赖注入
│   ├── tests/                      # pytest 单元测试（96 个）
│   └── requirements.txt
│
├── frontend/                       # Next.js + TypeScript 前端
│   ├── src/
│   │   ├── app/                    # App Router 页面
│   │   │   ├── login/              # 登录页
│   │   │   ├── register/           # 注册页
│   │   │   ├── chat/               # 聊天问答主页面
│   │   │   ├── admin/              # 管理后台
│   │   │   │   ├── kb/             # 知识库管理
│   │   │   │   ├── users/          # 用户管理
│   │   │   │   └── stats/          # 统计仪表盘
│   │   │   └── profile/            # 个人中心
│   │   ├── components/             # 可复用组件
│   │   │   └── session/            # 会话侧边栏
│   │   ├── stores/                 # Zustand 状态管理
│   │   │   ├── authStore.ts        # 认证状态
│   │   │   ├── chatStore.ts        # 聊天状态
│   │   │   └── sessionStore.ts     # 会话列表状态
│   │   └── lib/                    # 工具函数
│   │       └── api.ts              # Axios 实例 + 拦截器
│   └── vitest.config.ts
│
├── scripts/                        # 工具脚本
│   ├── seed_admin.py               # 管理员种子数据
│   ├── setup_db.sql                # 数据库初始化 SQL
│   └── test_*.py                   # 测试脚本
│
├── test_data/                      # 测试用知识库文档
│   ├── iPhone15_产品手册.md
│   ├── MacBookPro_2024_产品手册.md
│   ├── 售后政策.md
│   └── 618大促活动规则.md
│
├── start_backend.bat               # Windows 后端启动脚本
├── start_frontend.bat              # Windows 前端启动脚本
├── .env                            # 环境变量（不入库）
├── .gitignore
└── README.md
```

---

## 快速开始

### 前置条件

| 软件 | 版本 | 用途 |
|------|------|------|
| Python | 3.11+ | 后端运行环境 |
| Node.js | 20+ | 前端运行环境 |
| PostgreSQL | 16+ | 业务数据 + 向量存储 |

### 1. 申请百炼 API Key

1. 登录 [阿里云百炼控制台](https://bailian.console.aliyun.com/)
2. 开通百炼服务（新用户有 100 万 Token 免费额度）
3. 创建 API Key，复制备用

### 2. 安装 PostgreSQL + pgvector

```powershell
# 下载安装 PostgreSQL 16
# https://www.enterprisedb.com/downloads/postgres-postgresql-downloads

# 安装时使用 Stack Builder 勾选 pgvector 扩展
# 或手动下载 pgvector 放到 PostgreSQL 的 lib 目录

# 创建数据库
# 打开 pgAdmin 或 psql:
CREATE DATABASE rag_qa;
CREATE EXTENSION vector;
```

### 3. 配置环境变量

编辑 `backend/.env`：

```env
# 必填 — 百炼 API Key
DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxx

# 数据库
DATABASE_URL=postgresql+asyncpg://postgres:your_password@localhost:5432/rag_qa

# JWT — 请改为随机字符串！
JWT_SECRET_KEY=your-random-secret-key
```

### 4. 启动后端

```powershell
cd backend

# 创建虚拟环境
python -m venv venv
.\venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 数据库迁移
alembic upgrade head

# 创建管理员账号（admin / 123456）
python scripts/seed_admin.py

# 启动 FastAPI（http://localhost:8000）
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

或者双击 `start_backend.bat`

### 5. 启动前端

```powershell
cd frontend

# 安装依赖
npm install

# 启动 Next.js 开发服务器（http://localhost:3000）
npm run dev
```

或者双击 `start_frontend.bat`

### 6. 验证

```powershell
# 健康检查
curl http://localhost:8000/health

# API 文档（自动生成）
# 浏览器打开: http://localhost:8000/docs
```

---

## API 概览

### 认证

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/auth/register` | 注册 |
| POST | `/api/v1/auth/login` | 登录 → 返回 JWT |
| POST | `/api/v1/auth/refresh` | 刷新 Token |
| POST | `/api/v1/auth/logout` | 退出登录 |
| GET | `/api/v1/auth/me` | 当前用户信息 |

### 会话 & 问答

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/sessions` | 会话列表 |
| POST | `/api/v1/sessions` | 创建会话 |
| DELETE | `/api/v1/sessions/{id}` | 删除会话 |
| GET | `/api/v1/sessions/{id}/messages` | 历史消息 |
| POST | `/api/v1/sessions/{id}/chat` | 🔥 SSE 流式问答 |
| POST | `/api/v1/messages/{id}/feedback` | 消息反馈 |

### 管理后台

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/admin/documents` | 文档列表 |
| POST | `/api/v1/admin/documents/upload` | 上传文档 |
| DELETE | `/api/v1/admin/documents/{id}` | 删除文档 |
| POST | `/api/v1/admin/documents/{id}/reprocess` | 重新处理 |
| GET | `/api/v1/admin/stats` | 知识库统计 |
| GET | `/api/v1/admin/users` | 用户列表 |

---

## 数据库设计

```
User (用户)
  ├── 1:N ── ChatSession (会话)
  │             └── 1:N ── ChatMessage (消息)
  │                           └── 1:N ── Citation (引用来源)
  ├── 1:N ── Document (文档)
  │             └── 1:N ── DocumentChunk (分块 + 向量)
  └── 1:N ── RefreshToken (刷新令牌)
```

---

## 测试

```powershell
# 后端（96 个测试用例）
cd backend
.\venv\Scripts\python.exe -m pytest tests/ -v

# 前端（32 个测试用例）
cd frontend
npx vitest run
```

---

## 许可证

MIT License

---

## 作者

yzl设计项目 — 基于 LangChain 的企业级 RAG 知识库问答系统
