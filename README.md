# AI Commerce Growth Agent

> 面向电商运营场景的**企业级多 Agent 智能增长分析平台**,采用 Supervisor + 专业 Agent 协作架构,集成 RAG 知识库、会话记忆、MCP 电商平台网关、预测引擎、Copilot 助手与可视化 Dashboard,支持自然语言查询、数据文件上传、多轮对话,自动调度专业 Agent 完成端到端的运营分析与增长策略生成。

---

## 目录

- [核心特性](#核心特性)
- [系统架构](#系统架构)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
- [Docker 部署](#docker-部署)
- [配置说明](#配置说明)
- [项目结构](#项目结构)
- [API 接口](#api-接口)
- [Agent 详解](#agent-详解)
- [前端 Dashboard](#前端-dashboard)
- [MCP Gateway](#mcp-gateway)
- [数据中心](#数据中心)
- [模型中心](#模型中心)
- [知识库系统](#知识库系统)
- [企业级能力](#企业级能力)
- [测试](#测试)
- [开发计划](#开发计划)
- [许可证](#许可证)

---

## 核心特性

### 多 Agent 协作架构

系统采用 **Supervisor + 专业 Agent** 的分层协作架构,共集成 12 个专业 Agent:

| Agent | 职责 |
|-------|------|
| **Supervisor Agent** | 意图识别、任务调度,自动判断需要调用的 Agent 组合 |
| **Knowledge Agent** | 企业知识检索 + 会话历史检索,注入分析上下文 |
| **Sales Agent** | 销售数据深入分析(销售额、订单、商品洞察) |
| **User Agent** | 用户画像、行为分析、分层分析 |
| **Competitive Agent** | 竞品情报分析(市场调研、价格策略、卖点对比) |
| **Content Agent** | 内容生成(营销文案、商品描述) |
| **Advertising Agent** | 广告投放分析与优化 |
| **Strategy Agent** | 综合分析结果 + 企业知识,生成增长策略 |
| **Insight Agent** | 数据洞察提取与异常检测 |
| **Planner Agent** | 任务规划与分解 |
| **Executor Agent** | 策略执行与任务编排 |
| **Evaluator Agent** | 策略效果评估与反馈 |
| **Report Generator** | 整合多 Agent 结果,生成完整分析报告 |

### RAG 知识库系统

- **企业知识管理**:品牌知识、商品知识、营销知识、运营案例
- **智能文档处理**:自动文档切片、向量化、索引
- **多级 Embedding 降级**:`sentence-transformers` → OpenAI API → Mock
- **NumPy 向量存储**:轻量级向量数据库,支持相似度检索
- **上下文增强**:将企业知识注入 Agent 决策过程

### 会话记忆系统

- 会话历史存储与检索(每次交互的问题、响应、任务类型)
- 历史上下文自动注入(新查询自动关联历史会话)
- 跨会话检索(基于关键词匹配检索相关历史案例)
- 用户偏好提取(自动分析用户关注的任务类型)
- SQLite 数据库 + 内存缓存双重保障

### 企业级平台能力

- **RBAC 权限控制**:管理员 / 运营 / 分析师三角色体系
- **多租户隔离**:数据按租户隔离,支持多团队协作
- **Agent 追踪**:全链路 Agent 执行轨迹记录
- **LLM 成本追踪**:Token 用量与费用统计
- **Prompt 管理**:可配置的提示词模板库
- **评估系统**:策略效果评估与反馈闭环
- **审计日志**:关键操作全记录
- **限流防护**:IP 级请求限流

### MCP 电商平台网关

基于 **Model Context Protocol (MCP)** 协议的电商平台集成网关:

- 支持淘宝、京东等电商平台接入
- 统一工具接口:`search_products`、`get_product_detail`、`get_orders`、`analyze_reviews`、`get_ads_report`
- 动态 Tool 注册机制
- OAuth 授权层 + Redis 缓存层
- AES 加密存储平台 Token
- APScheduler 定时同步商品、订单、评论、广告数据

### 数据分析能力

- **销售分析**:销售额、订单数、客单价、商品排名、趋势分析
- **用户分析**:复购率、用户分层、地区分布、行为洞察
- **竞品分析**:市场调研、竞品搜索、价格策略对比、卖点差异分析
- **广告分析**:投放效果、ROI 分析、素材优化
- **策略生成**:结合企业知识的优化建议、行动计划
- **预测引擎**:基于历史数据的趋势预测

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    企业级 AI Commerce Growth Agent 平台                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │                        前端 Dashboard (React)                         │  │
│  │  概览 · 数据中心 · 模型中心 · Copilot · 知识库 · Agent监控 · 报表     │  │
│  └──────────────────────────────┬───────────────────────────────────────┘  │
│                                 │                                           │
│  ┌──────────────────────────────▼───────────────────────────────────────┐  │
│  │                      FastAPI 后端 (13 个路由模块)                     │  │
│  │  认证 · 智能分析 · 文件上传 · Dashboard · Growth · Prediction ·       │  │
│  │  LLM · Copilot · 数据中心 · 模型中心 · 知识库 · Agent监控 · MCP       │  │
│  └──────────────────────────────┬───────────────────────────────────────┘  │
│                                 │                                           │
│  ┌──────────────────────────────▼───────────────────────────────────────┐  │
│  │                   LangGraph 多 Agent 协作引擎                         │  │
│  │                                                                       │  │
│  │   ┌────────────┐    ┌─────────────────┐    ┌────────────────────┐   │  │
│  │   │ Supervisor │───▶│ Knowledge Agent │───▶│  条件路由           │   │  │
│  │   │  (意图识别) │    │ (RAG + 记忆检索) │    │ Sales→User→Strategy│   │  │
│  │   └────────────┘    └─────────────────┘    └─────────┬──────────┘   │  │
│  │                                                     │                │  │
│  │         ┌───────────┬───────────┬───────────┬────────┴──────┐       │  │
│  │         ▼           ▼           ▼           ▼               ▼       │  │
│  │    Sales Agent  User Agent  Competitive  Strategy Agent  Report     │  │
│  │    (销售分析)   (用户分析)   Agent       (增长策略)      Generator   │  │
│  │                              (竞品情报)                  (报告生成)  │  │
│  └──────────────────────────────┬───────────────────────────────────────┘  │
│                                 │                                           │
│  ┌──────────────┬───────────────┼───────────────┬──────────────────────┐  │
│  │  RAG 知识库  │  会话记忆     │  MCP Gateway   │  LLM 服务            │  │
│  │  (向量检索)  │  (多轮对话)   │  (电商平台)    │  (多模型管理)        │  │
│  └──────────────┴───────────────┴───────────────┴──────────────────────┘  │
│                                                                             │
│  ┌──────────────┬───────────────┬───────────────┬──────────────────────┐  │
│  │  SQLite/PG   │  Redis 缓存   │  Qdrant 向量  │  审计日志            │  │
│  │  (业务数据)  │  (限流/缓存)  │  (可选)       │  (操作记录)          │  │
│  └──────────────┴───────────────┴───────────────┴──────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 工作流编排

```
START
  ↓
[Supervisor] ──→ 意图识别 ──→ 任务调度
  ↓
[Knowledge Retrieval] ──→ 企业知识 + 会话记忆检索
  ↓
条件路由 (Conditional Routing)
  ├── Sales Agent      (销售分析)
  ├── User Agent       (用户分析)
  ├── Competitive Agent (竞品情报)
  └── Strategy Agent   (增长策略,结合企业知识)
  ↓
[Report Generator] ──→ 生成报告 + 保存会话记忆
  ↓
END
```

---

## 技术栈

### 后端

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.11+ | 编程语言 |
| FastAPI | 0.115+ | Web 框架 |
| LangGraph | 0.2+ | Agent 工作流编排 |
| LangChain | 0.3+ | LLM 集成框架 |
| langchain-openai | 0.2+ | OpenAI 兼容接口 |
| Pandas | 2.2+ | 数据分析 |
| Pydantic | 2.9+ | 数据校验 |
| NumPy | 1.24+ | 向量存储 |
| openpyxl | 3.1+ | Excel 文件处理 |
| PyJWT | 2.10+ | JWT 认证 |
| passlib + bcrypt | - | 密码加密 |
| sentence-transformers | 2.7+ | Embedding 服务 |
| cryptography | 44.0+ | AES 加密 |
| APScheduler | 3.10+ | 定时任务 |

### 前端

| 技术 | 版本 | 用途 |
|------|------|------|
| React | 18.3 | UI 框架 |
| Ant Design | 5.17 | 组件库 |
| ECharts | 5.5 | 数据可视化 |
| TypeScript | 5.7 | 类型安全 |
| Vite | 5.4 | 构建工具 |
| Axios | 1.7 | HTTP 客户端 |
| dayjs | 1.11 | 日期处理 |

### 基础设施

| 技术 | 用途 |
|------|------|
| Docker / Docker Compose | 容器化部署 |
| Nginx | 前端静态资源服务 + 反向代理 |
| PostgreSQL | 生产环境数据库 |
| Redis | 缓存 + 限流 |
| Qdrant | 向量数据库(可选) |

### LLM 支持

通过模型中心统一管理,支持以下提供商:

| 提供商 | Base URL | 模型示例 |
|--------|----------|---------|
| DeepSeek | `https://api.deepseek.com` | deepseek-v4-pro, deepseek-v4-flash |
| OpenAI | `https://api.openai.com/v1` | gpt-4o, gpt-3.5-turbo |
| Anthropic | `https://api.anthropic.com` | claude-3-sonnet |
| 阿里云百炼 | `https://dashscope.aliyuncs.com` | qwen-max |
| 智谱 AI | `https://open.bigmodel.cn` | glm-4 |

> 未配置 API Key 时,系统自动降级为智能模板模式,功能不受影响。

---

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+ (前端构建)
- pip 包管理器

### 一键启动(推荐)

```bash
# 进入项目目录
cd ai-commerce-agent

# 安装 Python 依赖
pip install -r requirements.txt

# 一键启动(后端 + 前端,自动构建前端)
python start.py
```

启动后访问 http://localhost:8000

**启动参数:**

```bash
python start.py                    # 生产模式(后端托管前端 dist)
python start.py --dev              # 后端开发模式(自动 reload)
python start.py --frontend-dev     # 前端 Vite 热更新(双进程)
python start.py --port 9000        # 自定义端口
python start.py --force            # 强制释放端口后重启
python start.py --no-browser       # 不自动打开浏览器
```

### 手动启动

#### 1. 后端

```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 设置 LLM API Key(可选)

# 启动后端
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. 前端

```bash
cd frontend

# 安装依赖
npm install

# 开发模式(热更新,端口 5173)
npm run dev

# 或构建生产版本
npm run build
```

#### 3. 初始化种子数据(可选)

```bash
# 生成完整的演示数据(用户、商品、订单、模型配置等)
python seed_full_data.py
```

### 访问地址

| 服务 | 地址 |
|------|------|
| 前端 Dashboard | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| 健康检查 | http://localhost:8000/health |

### 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | `admin` | `admin123` |
| 运营 | `operator` | `operator123` |
| 分析师 | `analyst` | `analyst123` |

> 生产环境部署后请立即修改默认密码。

---

## Docker 部署

### 使用 Docker Compose(推荐)

```bash
# 复制生产环境配置
cp .env.production .env
# 编辑 .env 设置真实密码和 API Key

# 一键启动全部服务
docker-compose up -d
```

**服务编排:**

| 服务 | 容器 | 端口 | 说明 |
|------|------|------|------|
| backend | ai-growth-backend | 8000 | FastAPI 后端 |
| frontend | ai-growth-frontend | 80 | Nginx 前端 |
| postgres | ai-growth-postgres | 5432 | PostgreSQL 数据库 |
| redis | ai-growth-redis | 6379 | Redis 缓存 |
| qdrant | ai-growth-qdrant | 6333/6334 | 向量数据库 |

### 单独构建镜像

```bash
# 后端镜像
docker build -f Dockerfile -t ai-growth-backend .

# 前端镜像
docker build -f Dockerfile.frontend -t ai-growth-frontend .
```

---

## 配置说明

所有配置通过 `.env` 文件管理,`.env.example` 为模板。

### 核心配置项

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `APP_ENV` | `development` | 环境标识(`development`/`production`/`testing`) |
| `DEBUG` | `true` | 调试模式 |
| `HOST` | `0.0.0.0` | 监听地址 |
| `PORT` | `8000` | 服务端口 |

### JWT 配置

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `JWT_SECRET` | `ai-commerce-agent-secret-key-2026` | JWT 签名密钥(**生产环境必须修改**) |
| `JWT_ALGORITHM` | `HS256` | 签名算法 |
| `JWT_ACCESS_TOKEN_EXPIRE_HOURS` | `24` | Access Token 有效期 |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh Token 有效期 |

### LLM 配置

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `LLM_BASE_URL` | `https://api.deepseek.com/v1` | LLM API 地址 |
| `LLM_API_KEY` | `your-api-key-here` | LLM API Key |
| `LLM_MODEL` | `deepseek-chat` | 默认模型 |
| `LLM_TEMPERATURE` | `0.3` | 生成温度 |
| `LLM_MAX_TOKENS` | `4096` | 最大 Token 数 |

> 也可通过前端「模型中心」页面在线配置,数据库配置优先于环境变量。

### 数据库配置

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `DATABASE_URL` | `sqlite:///./database/app.db` | 数据库连接(开发用 SQLite,生产用 PostgreSQL) |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis 连接 |
| `VECTOR_DB_URL` | `http://localhost:6333` | Qdrant 向量数据库地址 |

### 安全与限流

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `RATE_LIMIT_PER_MINUTE` | `60` | 每分钟请求限制 |
| `RATE_LIMIT_PER_HOUR` | `1000` | 每小时请求限制 |
| `ENABLE_RATE_LIMIT` | `true` | 是否启用限流 |
| `ENABLE_AUDIT_LOG` | `true` | 是否启用审计日志 |
| `ENABLE_LLM_TRACING` | `true` | 是否启用 LLM 追踪 |
| `CORS_ORIGINS` | `*` | CORS 允许来源(生产环境应限制) |

---

## 项目结构

```
ai-commerce-agent/
├── app/                            # 应用核心
│   ├── main.py                     # FastAPI 应用入口(路由注册、中间件)
│   ├── config.py                   # 配置管理(Pydantic Settings)
│   └── logger.py                   # 日志工具(带上下文)
│
├── agents/                         # Agent 模块
│   ├── graph.py                    # LangGraph 工作流编排
│   ├── growth_graph.py             # 自主增长工作流
│   ├── supervisor_agent.py         # 意图识别 + 任务调度
│   ├── knowledge_agent.py          # 企业知识 + 会话记忆检索
│   ├── sales_agent.py              # 销售分析
│   ├── user_agent.py               # 用户分析
│   ├── competitive_agent.py        # 竞品情报分析
│   ├── content_agent.py            # 内容生成
│   ├── advertising_agent.py        # 广告分析
│   ├── strategy_agent.py           # 增长策略
│   ├── insight_agent.py            # 数据洞察
│   ├── planner_agent.py            # 任务规划
│   ├── executor_agent.py           # 策略执行
│   ├── evaluator_agent.py          # 效果评估
│   ├── experiment_optimizer.py     # 实验优化
│   ├── prediction_agent.py         # 预测分析
│   ├── recommendation_agent.py     # 推荐引擎
│   └── state.py                    # Agent 状态定义
│
├── api/                            # API 路由层
│   ├── auth_api.py                 # 认证与用户管理
│   ├── chat.py                     # 智能对话分析
│   ├── upload.py                   # 文件上传分析
│   ├── dashboard_api.py            # Dashboard 仪表盘
│   ├── growth_api.py               # 自主增长
│   ├── prediction_api.py           # 预测引擎
│   ├── llm_api.py                  # LLM 增强服务
│   ├── copilot_api.py              # Copilot AI 助手
│   ├── data_center_api.py          # 数据中心
│   ├── model_center_api.py         # 模型中心
│   ├── knowledge_api.py            # 知识库管理
│   ├── agent_api.py                # Agent 监控与成本
│   └── mcp_api.py                  # MCP 数据集成
│
├── services/                       # 业务服务层
│   ├── llm_service.py              # LLM 调用(双模式 + 模型中心)
│   ├── model_manager.py            # 模型配置管理(脱敏)
│   ├── auth_service.py             # 认证服务(JWT)
│   ├── auth_dependencies.py        # FastAPI 认证依赖
│   ├── copilot_service.py          # Copilot 会话管理
│   ├── data_validator.py           # 数据校验
│   ├── excel_parser.py             # Excel 解析
│   ├── field_mapper.py             # 字段映射
│   ├── knowledge_manager.py        # 知识库管理
│   ├── sales_analysis_service.py   # 销售分析服务
│   ├── agent_mcp_adapter.py        # Agent-MCP 适配器
│   └── mcp_integration.py          # MCP 集成服务
│
├── database/                       # 数据库模型
│   ├── copilot_models.py           # Copilot 数据(会话、模型配置)
│   ├── enterprise_models.py        # 企业数据(用户、租户、LLM用量)
│   ├── dashboard_models.py         # Dashboard 数据
│   ├── growth_models.py            # 增长计划数据
│   ├── advertising_models.py       # 广告数据
│   └── prediction_models.py        # 预测数据
│
├── dashboard/                      # Dashboard 服务
│   ├── metrics_service.py          # 指标计算
│   ├── insight_service.py          # AI 洞察生成
│   ├── alert_service.py            # 告警服务
│   └── report_service.py           # 报表服务
│
├── knowledge/                      # RAG 知识库
│   ├── documents/                  # 企业知识文档
│   │   ├── brand/                  # 品牌知识
│   │   ├── products/               # 商品知识
│   │   ├── marketing/              # 营销知识
│   │   └── operations/             # 运营规范
│   ├── embeddings/                 # Embedding 服务
│   ├── rag/                        # RAG 核心(加载/切片/向量/检索)
│   ├── memory/                     # 会话记忆
│   └── vector_db/                  # 向量存储
│
├── mcp/                            # MCP 工具层
│   ├── server.py                   # MCP 服务
│   ├── tool_calling.py             # 工具调用
│   ├── rag_connector.py            # RAG 连接器
│   └── connectors/                 # 平台连接器
│
├── mcp_gateway/                    # MCP Gateway(企业级)
│   ├── server.py                   # 网关服务
│   ├── protocols.py                # JSON-RPC 协议
│   ├── registry.py                 # 工具注册中心
│   ├── security.py                 # 安全层(限流、审计)
│   ├── auth/                       # OAuth 授权
│   ├── connectors/                 # 电商平台连接器
│   │   ├── taobao/                 # 淘宝
│   │   └── jd/                     # 京东
│   └── tools/                      # 平台工具
│
├── ml/                             # 机器学习模块
│   ├── feature_engineering.py      # 特征工程
│   ├── model_service.py            # 模型服务
│   └── mock_models.py              # Mock 模型
│
├── scheduler/                      # 定时任务
│   └── sync_job.py                 # 数据同步任务
│
├── data_sync/                      # 数据同步服务
│   └── sync_service.py             # 同步服务
│
├── states/                         # 状态定义
│   ├── agent_state.py              # Agent 状态
│   └── growth_state.py             # 增长状态
│
├── frontend/                       # 前端 Dashboard
│   ├── src/
│   │   ├── pages/                  # 页面组件
│   │   ├── components/             # 通用组件
│   │   ├── api/                    # API 调用
│   │   └── assets/                 # 静态资源
│   ├── package.json
│   └── vite.config.ts
│
├── tests/                          # 测试模块
├── data/                           # 数据目录(上传文件)
├── database/                       # SQLite 数据库文件
├── logs/                           # 日志目录
├── exports/                        # 数据导出目录
│
├── app/main.py                     # 应用入口
├── start.py                        # 一键启动脚本
├── stop.py                         # 停止脚本
├── seed_data.py                    # 基础种子数据
├── seed_full_data.py               # 完整种子数据
├── export_excel.py                 # Excel 导出工具
├── Dockerfile                      # 后端镜像
├── Dockerfile.frontend             # 前端镜像
├── docker-compose.yml              # Docker Compose 编排
├── nginx.conf                      # Nginx 配置
├── requirements.txt                # Python 依赖
├── .env.example                    # 环境变量模板
├── .env.production                 # 生产环境配置模板
└── .gitignore
```

---

## API 接口

系统共注册 13 个路由模块,完整文档请访问 http://localhost:8000/docs

### 认证与用户管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/auth/login` | 用户登录,返回 JWT Token |
| POST | `/api/auth/refresh` | 刷新 Token |
| GET | `/api/auth/me` | 获取当前用户信息 |
| GET | `/api/users` | 用户列表(管理员) |

### 智能分析

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat` | 智能对话分析(支持会话记忆) |
| POST | `/api/quick-analysis` | 快速分析 |
| POST | `/api/upload-analysis` | 上传 Excel + 分析需求 |
| GET | `/api/supported-tasks` | 支持的任务类型 |
| GET | `/api/memory/{session_id}` | 获取会话历史 |
| GET | `/api/memory/search` | 搜索历史交互 |
| GET | `/api/memory/stats` | 会话记忆统计 |
| DELETE | `/api/memory/{session_id}` | 清理会话缓存 |

**对话分析请求示例:**

```json
{
  "user_query": "分析一下我们最近的销售情况",
  "file_name": null,
  "has_file": false,
  "session_id": "optional-session-id"
}
```

### 文件上传与数据中心

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/upload` | 上传 Excel 数据文件 |
| POST | `/api/upload-sales` | 上传销售数据(兼容接口) |
| GET | `/api/data-center/imports` | 数据导入记录 |
| GET | `/api/data-center/metrics` | 数据指标概览 |

### Dashboard 仪表盘

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/dashboard/overview` | 概览数据 |
| GET | `/api/dashboard/kpi` | KPI 指标 |
| GET | `/api/dashboard/trends` | 趋势数据 |
| GET | `/api/insights` | AI 洞察列表 |
| GET | `/api/reports` | 报表列表 |

### 模型中心

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/model-center/models` | 模型配置列表(API Key 脱敏) |
| POST | `/api/model-center/models` | 添加模型配置 |
| PUT | `/api/model-center/models/{id}` | 更新模型配置 |
| DELETE | `/api/model-center/models/{id}` | 删除模型配置 |
| POST | `/api/model-center/models/{id}/set-default` | 设置默认模型 |
| POST | `/api/model-center/models/{id}/test` | 测试模型连接 |
| GET | `/api/model-center/service-status` | LLM 服务状态 |
| POST | `/api/model-center/reload` | 重新加载模型配置 |

### Copilot AI 助手

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/copilot/sessions` | 创建会话 |
| GET | `/api/copilot/sessions` | 会话列表 |
| POST | `/api/copilot/sessions/{id}/messages` | 发送消息 |
| GET | `/api/copilot/sessions/{id}/messages` | 消息历史 |

### Agent 监控与成本

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/agent/traces` | Agent 执行轨迹 |
| GET | `/api/agent/tasks` | Agent 任务列表 |
| GET | `/api/agent/logs` | Agent 日志 |
| GET | `/api/llm/usage` | LLM 用量统计 |
| GET | `/api/llm/cost` | LLM 成本统计 |

### 预测引擎

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/predictions` | 预测列表 |
| POST | `/api/predictions` | 创建预测任务 |
| GET | `/api/predictions/{id}` | 预测详情 |

### 自主增长

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/growth/plans` | 增长计划列表 |
| POST | `/api/growth/plans` | 创建增长计划 |
| GET | `/api/growth/strategies` | 策略记忆 |
| GET | `/api/growth/experiments` | 实验列表 |
| GET | `/api/growth/alerts` | 告警事件 |

### 知识库

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/knowledge/bases` | 知识库列表 |
| POST | `/api/knowledge/bases` | 创建知识库 |
| POST | `/api/knowledge/documents` | 上传知识文档 |
| GET | `/api/knowledge/search` | 知识检索 |

### MCP 数据集成

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/mcp/health` | MCP Gateway 健康检查 |
| GET | `/mcp/status` | Gateway 状态 |
| GET | `/mcp/tools` | 工具列表 |
| POST | `/mcp` | JSON-RPC 入口(tools/list, tools/call, tools/discover) |
| POST | `/mcp/route` | 智能路由 |
| POST | `/mcp/auth` | 平台授权 |
| POST | `/mcp/sync` | 数据同步 |
| GET | `/api/mcp/status` | Gateway 状态(前端用) |
| GET | `/api/mcp/tools` | 工具列表(前端用) |

### 健康检查

```bash
curl http://localhost:8000/health
```

```json
{
  "status": "healthy",
  "app_name": "AI Commerce Growth Agent",
  "version": "1.0.0",
  "architecture": "multi-agent",
  "edition": "enterprise",
  "agents": [
    "supervisor", "sales_agent", "user_agent", "competitive_agent",
    "content_agent", "advertising_agent", "strategy_agent", "insight_agent",
    "report_generator", "planner_agent", "executor_agent", "evaluator_agent"
  ],
  "enterprise_features": {
    "rbac": true,
    "multi_tenant": true,
    "agent_trace": true,
    "llm_cost_tracking": true,
    "prompt_management": true,
    "evaluation_system": true,
    "audit_logging": true,
    "rate_limit": true
  }
}
```

---

## Agent 详解

### Supervisor Agent

- **职责**:意图识别、任务调度
- **输入**:用户查询文本
- **核心算法**:关键词权重评分 + 组合任务检测
- **输出**:任务类型 + 需要调用的 Agent 列表

### Knowledge Retrieval Agent

- **职责**:企业知识检索 + 会话历史检索
- **能力**:
  - 从 RAG 知识库检索相关企业知识(品牌/商品/营销/案例)
  - 从会话记忆检索当前会话历史和相关历史案例
  - 合并知识和历史上下文
- **输出**:`knowledge_context`, `knowledge_sources`

### Sales Agent

- **职责**:销售数据深入分析
- **能力**:销售额统计、趋势分析、商品排名、问题诊断
- **输出**:`sales_summary`, `key_metrics`, `problems`, `data_insights`

### User Agent

- **职责**:用户画像与行为分析
- **能力**:复购分析、用户分层、地区分布、用户洞察
- **输出**:`user_profile`, `user_segments`, `user_insights`

### Competitive Agent

- **职责**:竞品情报分析
- **能力**:
  - 竞品搜索(SearchTool:Tavily API + Mock 降级)
  - 竞品详情抓取(ScraperTool:网页抓取 + Mock 降级)
  - 价格策略分析(价格区间、价格带、定价策略洞察)
  - 卖点差异分析(核心卖点提取、差异化对比)
  - 用户反馈挖掘(ReviewAnalysisTool:情感分析、主题提取、痛点识别)
  - 市场机会与威胁识别
- **输出**:`competitive_summary`, `competitors`, `price_analysis`, `feature_analysis`, `review_analysis`, `opportunities`, `threats`

### Strategy Agent

- **职责**:生成增长策略(结合企业知识)
- **能力**:整合销售+用户分析结果,结合企业知识生成业务相关建议
- **输出**:`strategy_summary`, `recommendations`, `action_plan`

### Report Generator

- **职责**:整合多 Agent 结果生成最终报告 + 保存会话记忆
- **输出**:`final_report`, `report_summary`
- **附加**:自动将交互保存到会话记忆

### 意图识别示例

| 用户查询 | 识别结果 | 调用的 Agent |
|---------|---------|------------|
| 分析销售数据表现 | `sales_analysis` | supervisor, knowledge, sales_agent |
| 用户画像分析 | `user_analysis` | supervisor, knowledge, user_agent |
| 竞品分析怎么做 | `competitive_analysis` | supervisor, knowledge, competitive_agent |
| 如何提升转化率 | `growth_strategy` | supervisor, knowledge, strategy_agent |
| 为什么销售下降,怎么解决 | `combined` | supervisor, knowledge, sales_agent, strategy_agent |
| 用户复购率低怎么办 | `combined` | supervisor, knowledge, user_agent, strategy_agent |
| 对比我们和竞品的差距 | `combined` | supervisor, knowledge, competitive_agent, strategy_agent |

---

## 前端 Dashboard

基于 React 18 + Ant Design 5 + ECharts 构建的企业级可视化 Dashboard。

### 页面模块

| 页面 | 路径 | 功能 |
|------|------|------|
| 登录 | `/login` | 用户登录 |
| 概览 | `/` | 核心 KPI、趋势图、AI 洞察 |
| 数据中心 | `/data-center` | 数据导入、文件管理 |
| 模型中心 | `/model-center` | LLM 模型配置、连接测试 |
| Copilot | `/copilot` | AI 对话助手 |
| 知识库 | `/knowledge` | 知识库管理 |
| Agent 监控 | `/agent-monitor` | Agent 执行监控 |
| Agent 日志 | `/agent-logs` | Agent 执行日志 |
| 洞察 | `/insights` | AI 洞察列表 |
| 报表 | `/reports` | 运营报表 |
| 告警 | `/alerts` | 告警事件 |
| 实验管理 | `/experiments` | A/B 实验管理 |
| 增长计划 | `/growth-plans` | 增长计划管理 |
| 策略记忆 | `/strategy-memory` | 策略历史 |
| 任务 | `/tasks` | 任务管理 |
| LLM 成本 | `/llm-cost` | LLM 用量与成本 |
| Prompt 管理 | `/prompts` | 提示词模板 |
| 平台连接 | `/platform-connect` | 电商平台接入 |
| 系统 | `/system` | 系统设置 |

### 前端开发

```bash
cd frontend

# 安装依赖
npm install

# 开发模式(端口 5173,热更新)
npm run dev

# 构建
npm run build

# 代码检查
npm run lint
```

---

## MCP Gateway

MCP Gateway 是基于 **Model Context Protocol** 的电商平台集成网关,为 AI Agent 提供统一的电商平台访问能力。

### 核心组件

| 组件 | 说明 |
|------|------|
| **Tool Registry** | 动态工具注册中心,支持运行时注册 |
| **Auth Layer** | OAuth 授权层,平台 Token AES 加密存储 |
| **Cache Layer** | Redis 缓存层,减少重复请求 |
| **Connectors** | 电商平台连接器(淘宝、京东) |

### 统一工具接口

所有平台工具遵循统一接口规范:

| 工具 | 说明 |
|------|------|
| `search_products` | 商品搜索 |
| `get_product_detail` | 商品详情 |
| `get_orders` | 订单查询 |
| `analyze_reviews` | 评论分析 |
| `get_ads_report` | 广告报表 |

### 通信协议

MCP Client 与 Gateway 之间通过 **JSON-RPC over HTTP** 通信:

```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "search_products",
    "arguments": { "keyword": "口红", "platform": "taobao" }
  },
  "id": 1
}
```

### 定时同步

基于 APScheduler 的定时数据同步服务:

- 商品数据同步
- 订单数据同步
- 评论数据同步
- 广告数据同步

---

## 数据中心

支持 4 种数据类型的 Excel 导入,导入后自动触发规则分析 + LLM 异步分析。

### 支持的数据类型

| 数据类型 | 说明 | 关键字段 |
|---------|------|---------|
| `sales` | 销售数据 | 订单ID、用户ID、商品名称、销售价格、订单金额、购买时间、地区 |
| `advertising` | 广告数据 | 广告计划、展现量、点击量、消耗、ROI |
| `user` | 用户数据 | 用户ID、注册时间、活跃度、消费金额 |
| `product` | 商品数据 | 商品名称、品牌、售价、评分、分类 |

### 数据导入流程

```
Excel 上传 → 字段映射 → 数据校验 → 入库(data_source=imported)
                                         ↓
                          ┌──────────────┴──────────────┐
                          ▼                             ▼
                   规则分析(同步)              LLM 分析(异步)
                   · 销售概览                    · AI 洞察生成
                   · 趋势分析                    · 异常检测
                   · 商品排名                    · 策略建议
```

### Excel 字段映射

产品数据导入支持智能字段映射:

| Excel 字段 | 系统字段 |
|-----------|---------|
| 品牌 | brand |
| 售价 | price |
| 评分 | rating |

---

## 模型中心

模型中心提供可视化的 LLM 模型配置管理,支持多提供商切换。

### 功能

- 添加 / 编辑 / 删除模型配置
- 设置默认模型
- 在线测试模型连接
- API Key 脱敏显示(前 4 位 + **** + 后 4 位)
- 数据库配置优先于环境变量
- 配置变更自动热加载(无需重启)

### 支持的提供商

| 提供商 | Base URL | 推荐模型 |
|--------|----------|---------|
| DeepSeek | `https://api.deepseek.com` | deepseek-v4-pro, deepseek-v4-flash |
| OpenAI | `https://api.openai.com/v1` | gpt-4o, gpt-3.5-turbo |
| Anthropic | `https://api.anthropic.com` | claude-3-sonnet |
| 阿里云 | `https://dashscope.aliyuncs.com` | qwen-max |
| 智谱 AI | `https://open.bigmodel.cn` | glm-4 |

### API Key 安全

- 数据库**明文存储**(LLM 调用需要)
- API 返回时**自动脱敏**
- 前端编辑时不含 `*` 的值才更新,含 `*` 视为损坏并清空
- 数据导出时**自动移除** api_key 字段

---

## 知识库系统

### 企业知识文档

```
knowledge/documents/
├── brand/                  # 品牌知识
│   ├── 品牌价值观.md
│   ├── 品牌发展历程.md
│   └── 品牌定位与调性.md
├── products/               # 商品知识
│   ├── 产品-丝绒哑光口红系列.md
│   ├── 产品-氨基酸温和洗面奶.md
│   ├── 明星产品-双抗精华面霜.md
│   ├── 明星产品-小银管防晒精华.md
│   └── 明星产品-神仙水.md
├── marketing/              # 营销知识
│   ├── 618大促运营复盘.md
│   ├── 双11大促策略.md
│   ├── 小红书种草方法论.md
│   └── 抖音直播运营手册.md
└── operations/             # 运营规范
    ├── 供应链管理规范.md
    └── 客户服务标准.md
```

### RAG 流程

```
文档加载(loader) → 文档切片(splitter) → 向量化(embedding) → 存储(vector_store)
                                                                     ↓
用户查询 ──→ 检索器(retriever) ──→ 相似度匹配 ──→ 返回相关知识片段
```

### Embedding 多级降级

1. **首选**:`sentence-transformers`(本地模型,免费)
2. **降级 1**:OpenAI Embedding API
3. **降级 2**:Mock 向量(基于哈希)

---

## 企业级能力

### RBAC 权限控制

| 角色 | 权限 |
|------|------|
| `admin` | 全部功能(用户管理、模型配置、平台接入) |
| `operator` | 数据导入、分析、报表查看 |
| `analyst` | 数据分析、洞察查看 |

### 多租户隔离

- 数据按 `tenant_id` 字段隔离
- 用户绑定租户,查询自动过滤
- LLM 用量按租户统计

### Agent 追踪

- 全链路 Agent 执行轨迹记录
- 每个节点的输入、输出、耗时
- 支持 trace_id 关联查询

### LLM 成本追踪

- Token 用量记录(输入 / 输出)
- 成本计算(按模型计费)
- 按租户、Agent、时间维度统计

### 审计日志

- 关键操作全记录(登录、配置变更、数据导入)
- 审计日志独立存储(`logs/audit/`)
- 包含操作人、时间、操作类型、详情

---

## 测试

### 运行测试

```bash
# 运行所有测试
pytest tests/ -v

# 运行指定测试
pytest tests/test_workflow.py -v
pytest tests/test_supervisor.py -v
pytest tests/test_enterprise_platform.py -v

# 生成测试报告
pytest tests/ -v --tb=short
```

### 测试覆盖

| 测试文件 | 覆盖范围 |
|---------|---------|
| `test_workflow.py` | LangGraph 工作流集成 |
| `test_supervisor.py` | Supervisor Agent 意图识别 |
| `test_agent_state.py` | Agent 状态管理 |
| `test_api.py` | API 接口测试 |
| `test_enterprise_platform.py` | 企业级功能(认证、租户、LLM用量) |
| `test_competitive_*.py` | 竞品分析功能 |
| `test_conversation_memory.py` | 会话记忆系统 |
| `test_content_agent*.py` | 内容生成 Agent |
| `test_prediction_*.py` | 预测引擎 |
| `test_dashboard_s8.py` | Dashboard 功能 |
| `verify_*.py` | MCP 架构验证 |

---

## 开发计划

### 已完成

- [x] **Sprint 1**:项目架构设计与基础模块
- [x] **Sprint 2**:Supervisor Agent + 专业 Agent 实现
- [x] **Sprint 3**:LangGraph 工作流编排
- [x] **Sprint 4**:FastAPI 接口升级
- [x] **Sprint 5**:测试覆盖
- [x] **Sprint 6**:RAG 知识库系统
- [x] **Sprint 7**:会话记忆系统
- [x] **Sprint 8**:AI 竞品情报 Agent
- [x] **Sprint 9**:LLM 增强报告生成
- [x] **Sprint 10**:企业级平台(RBAC、多租户、Agent 追踪、成本管理)
- [x] **Sprint 11**:MCP Gateway 电商平台集成
- [x] **Sprint 12**:Dashboard 可视化与数据中心
- [x] **Sprint 13**:模型中心与多 LLM 管理
- [x] **Sprint 14**:预测引擎与 Copilot 助手
- [x] **Sprint 15**:Docker 容器化部署

### 后续规划

- [ ] **Sprint 16**:多 Agent 协同优化(Agent 间通信协议)
- [ ] **Sprint 17**:更多电商平台接入(拼多多、抖音电商)
- [ ] **Sprint 18**:实时数据流处理(Kafka 集成)
- [ ] **Sprint 19**:A/B 实验平台增强
- [ ] **Sprint 20**:多模态分析(图片、视频内容理解)

---

## 错误处理

| 错误类型 | HTTP 状态码 | 说明 |
|----------|------------|------|
| 用户查询为空 | 400 | chat 接口 |
| 文件格式错误 | 400 | 非 Excel 文件 |
| 文件过大 | 400 | 超过 10MB |
| 认证失败 | 401 | Token 无效或过期 |
| 权限不足 | 403 | 角色权限不足 |
| 资源不存在 | 404 | 路径错误 |
| 请求过于频繁 | 429 | 触发限流 |
| Agent 执行失败 | 500 | 工作流异常 |
| LLM 调用失败 | 自动降级 | 使用模板生成 |

---

## 许可证

MIT License

Copyright (c) 2026 AI Commerce Growth Agent
