# DocReview - 通用文档校对智能体

## 项目简介

DocReview 是一个结合传统 NLP 校对能力和大模型内容理解能力的通用文档校对系统。采用插件化管道架构，每个校对维度为独立插件，支持配置启用/禁用/排序。

## 校对能力矩阵

| 类型 | 插件 | 优先级 | 说明 |
|------|------|--------|------|
| 传统校对 | typo（字词纠错） | P0 | 错别字、多字少字、形近字、音近字 |
| 传统校对 | grammar（语法检查） | P0 | 语序颠倒、成分残缺、搭配不当 |
| 传统校对 | punctuation（标点规范） | P0 | 重复标点、中英文混用、缺失标点 |
| 传统校对 | sensitive_word（敏感词过滤） | P2 | 政治、暴力、色情、广告、违禁词 |
| AI 校对 | knowledge（知识错误） | P0 | 事实错误、术语错误、成语误用 |
| AI 校对 | collocation（固定搭配） | P0 | 政治术语、专业术语、法律术语搭配 |
| AI 校对 | political（政治差错） | P1 | 涉台表述、机构名称、领导人信息 |
| AI 校对 | ideology（意识形态） | P1 | 主权争议、宗教敏感、民族问题 |

## 技术栈

- **后端**：Python 3.12 + FastAPI + SQLAlchemy + Celery + Redis
- **前端**：React 18 + TypeScript + Ant Design + Vite
- **移动端**：Flutter（Android + iOS）
- **数据库**：PostgreSQL 16 + Redis 7
- **大模型**：OpenAI / Claude API（可配置切换）
- **部署**：Docker + docker-compose

## 项目结构

```
DocReview/
├── backend/                    # Python 后端
│   ├── app/
│   │   ├── api/               # RESTful API
│   │   │   └── endpoints/     # 路由端点
│   │   ├── core/              # 核心配置
│   │   ├── models/            # 数据库模型
│   │   │   ├── models.py      # 公共模型
│   │   │   └── plugins/       # 插件独立模型
│   │   │       ├── typo.py
│   │   │       ├── political.py
│   │   │       ├── grammar.py
│   │   │       └── ...
│   │   ├── schemas/           # Pydantic Schema
│   │   ├── services/          # 业务逻辑
│   │   │   ├── plugins/       # 校对插件（8个）
│   │   │   ├── rule_services/ # 插件独立规则服务
│   │   │   │   ├── typo_service.py
│   │   │   │   ├── political_service.py
│   │   │   │   └── ...
│   │   │   └── parsers/       # 文档解析器
│   │   ├── tasks/             # Celery 异步任务
│   │   └── main.py            # FastAPI 入口
│   ├── alembic/               # 数据库迁移
│   │   └── versions/          # 迁移版本
│   ├── scripts/               # 脚本
│   │   └── init_rules.py      # 初始化默认规则
│   ├── tests/                 # 单元测试
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                   # React 前端
│   ├── src/
│   │   ├── components/        # UI 组件
│   │   ├── pages/             # 页面
│   │   ├── services/          # API 服务
│   │   └── types/             # TypeScript 类型
│   ├── Dockerfile
│   └── package.json
├── mobile/                     # Flutter 移动端
│   └── lib/
│       ├── models/            # 数据模型
│       ├── services/          # API 服务
│       └── screens/           # 页面
├── docker-compose.yml          # 容器编排（开发）
├── docker-compose.server.yml   # 容器编排（生产）
└── README.md
```

## 快速开始

### Docker 一键部署

```bash
# 1. 克隆项目
git clone <repo-url> DocReview && cd DocReview

# 2. 配置环境变量
cp backend/.env.example backend/.env
# 编辑 .env，填入大模型 API Key

# 3. 启动所有服务
docker-compose up -d --build
# 容器启动时自动完成：
# - 数据库迁移（alembic upgrade head）
# - 初始化默认规则（python scripts/init_rules.py）
# - 启动应用服务

# 4. 访问
# 前端：http://localhost:3000
# API 文档：http://localhost:8000/docs
# Flower 监控：docker-compose --profile monitoring up -d
```

> **注意**：首次启动或重新构建后，系统会自动初始化默认规则数据。重复执行 `docker-compose up` 不会重复插入数据。

### 本地开发

#### 后端

```bash
cd backend

# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env

# 启动 PostgreSQL 和 Redis（需提前安装）
# 或使用 docker-compose 只启动基础设施：
# docker-compose up -d postgres redis

# 启动 API 服务
uvicorn app.main:app --reload --port 8000

# 启动 Celery Worker（新终端）
celery -A app.tasks.celery_app:celery_app worker --loglevel=info
```

#### 前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
# 访问 http://localhost:3000
```

#### 移动端

```bash
cd mobile

# 获取依赖
flutter pub get

# 启动开发
flutter run
```

#### 运行测试

```bash
cd backend
pytest tests/ -v --cov=app
```

## API 接口概览

### 文档管理

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/documents/upload` | 上传文档（支持 docx/pdf/txt/md） |
| GET | `/api/v1/documents` | 文档列表 |
| GET | `/api/v1/documents/{id}` | 文档详情 |
| DELETE | `/api/v1/documents/{id}` | 删除文档 |

### 校对任务

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/tasks` | 创建校对任务（基于已上传文档） |
| POST | `/api/v1/tasks/text` | 直接文本校对（无需上传文档） |
| GET | `/api/v1/tasks` | 任务列表（支持状态筛选） |
| GET | `/api/v1/tasks/{id}` | 任务详情（含文档内容和问题列表） |
| POST | `/api/v1/tasks/{id}/confirm` | 确认校对结果（状态：completed → confirmed） |
| DELETE | `/api/v1/tasks/{id}` | 删除任务（软删除） |
| GET | `/api/v1/tasks/{id}/statistics` | 任务统计信息 |
| GET | `/api/v1/tasks/{id}/export` | 导出修改后的文档（保持原格式） |

### 校对问题

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/tasks/{id}/issues` | 问题列表（支持分类/严重程度/操作状态筛选） |
| PUT | `/api/v1/tasks/{id}/issues/{issue_id}/action` | 操作单个问题（采纳/忽略/误报） |
| PUT | `/api/v1/tasks/{id}/issues/{issue_id}/edit` | 编辑问题（自定义修改文本） |
| PUT | `/api/v1/tasks/{id}/issues/batch-action` | 批量操作问题 |

### 插件管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/plugins` | 插件列表 |
| GET | `/api/v1/plugins/{name}` | 插件详情 |
| PUT | `/api/v1/plugins/{name}` | 更新插件配置（启用/禁用/优先级） |

### 规则管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/rules` | 规则列表（支持插件/类型筛选） |
| POST | `/api/v1/rules` | 创建规则 |
| GET | `/api/v1/rules/{id}` | 规则详情 |
| PUT | `/api/v1/rules/{id}` | 更新规则 |
| DELETE | `/api/v1/rules/{id}` | 删除规则 |
| GET | `/api/v1/rules/sensitive-words` | 敏感词列表 |
| POST | `/api/v1/rules/sensitive-words` | 创建敏感词 |
| POST | `/api/v1/rules/sensitive-words/batch` | 批量创建敏感词 |
| DELETE | `/api/v1/rules/sensitive-words/{id}` | 删除敏感词 |
| GET | `/api/v1/rules/prompts` | 提示词列表 |
| GET | `/api/v1/rules/prompts/{plugin_name}` | 获取插件提示词 |
| POST | `/api/v1/rules/prompts` | 创建/更新提示词 |
| DELETE | `/api/v1/rules/prompts/{plugin_name}` | 删除提示词 |

### 实时通信

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/sse/tasks/{id}/progress` | SSE 实时进度推送 |
| GET | `/health` | 健康检查 |

---

## 任务删除说明

- **删除方式**：软删除，设置 `deleted_at` 时间戳，数据仍保留在数据库中
- **删除范围**：任务本身，关联的校对问题（issues）仍保留
- **处理中任务**：若任务状态为 `processing`，会尝试撤销 Celery 异步任务
- **已删除任务**：无法查询、操作或导出，返回 404 错误

---

## 问题操作说明

每个校对问题支持以下操作：

| 操作 | 说明 |
|------|------|
| `accepted` | 采纳建议，导出时使用 `suggested_text` 替换原文 |
| `ignored` | 忽略问题，导出时保持原文不变 |
| `false_positive` | 标记为误报，导出时保持原文不变 |
| `edited` | 自定义编辑，导出时使用 `edited_text` 替换原文 |

---

## 文档导出说明

- 导出格式：保持用户上传文档的原始格式（docx/txt/md）
- 导出时机：任务状态为 `completed` 或 `confirmed` 时可导出
- 修改应用规则：
  - `accepted` 问题 → 使用 `suggested_text` 替换
  - `edited` 问题 → 使用 `edited_text` 替换
  - 其他状态 → 保持原文不变

完整 API 文档请访问 `http://localhost:8000/docs`（Swagger UI）

## 架构设计

### 插件化管道

```
文档输入 → 文档解析 → [字词纠错] → [语法检查] → [标点规范] → [敏感词过滤]
                        → [知识错误] → [固定搭配] → [政治差错] → [意识形态]
                        → 结果聚合 → 持久化存储
```

### 任务状态机

```
待处理(pending) → 校对中(processing) → 已完成(completed) → 已确认(confirmed)
                                      ↘ 失败(failed)
```

### 长文档分段处理

超过 2000 字符的文档自动分段处理，支持智能断句（在句子边界切分），分段间有 200 字符重叠以避免遗漏。

## 规则配置化

### 概述

所有插件的检测规则均已**模块化配置**，每个插件拥有独立的数据库表，实现完全解耦。支持：
- **独立部署**：每个插件可单独部署、升级、替换
- **热插拔**：添加/删除插件只需创建/删除对应表
- **独立扩展**：插件可自定义特有字段，不影响其他插件
- **数据隔离**：各插件数据独立，支持独立备份迁移

### 数据库表结构（独立表设计）

| 插件 | 规则表 | 提示词表 |
|------|--------|----------|
| typo（字词纠错） | `typo_rules` | - |
| political（政治差错） | `political_rules` | `political_prompts` |
| grammar（语法检查） | `grammar_rules` | - |
| punctuation（标点规范） | `punctuation_rules` | - |
| collocation（固定搭配） | `collocation_rules` | `collocation_prompts` |
| ideology（意识形态） | - | `ideology_prompts` |
| knowledge（知识错误） | - | `knowledge_prompts` |
| sensitive_word（敏感词） | `sensitive_words` | - |

### 规则类型映射

| 插件 | 规则类型 | 说明 |
|------|----------|------|
| typo | `typo_dict` | 错别字映射 |
| typo | `de_pattern` | "的地得"规则 |
| typo | `repeat_whitelist` | 合法重复字符 |
| political | `political_rule` | 政治表述规则 |
| political | `institution_name` | 机构名称 |
| grammar | `word_order` | 语序规则 |
| grammar | `incomplete` | 成分残缺 |
| punctuation | `en_cn_mapping` | 中英标点映射 |
| collocation | `collocation_error` | 搭配错误 |

### 敏感词类别

| 类别 | 说明 | 默认严重程度 |
|------|------|--------------|
| `political` | 政治敏感 | error |
| `violence` | 暴力内容 | error |
| `pornography` | 色情内容 | error |
| `advertising` | 广告内容 | warning |
| `prohibited` | 违禁内容 | error |

### 自动初始化

Docker 容器启动时自动完成：

1. **数据库迁移**：`alembic upgrade head`
2. **初始化默认规则**：`python scripts/init_rules.py`
3. **启动应用**：`uvicorn app.main:app`

初始化脚本具有**幂等性**，会检查已存在的数据，不会重复插入，支持多次执行。

```bash
# 完整部署流程
docker-compose down
docker-compose up -d --build
# 自动完成：迁移 + 初始化规则 + 启动服务
```

### 规则管理 API

```bash
# 添加错别字规则
curl -X POST http://localhost:8000/api/v1/rules/typo \
  -H "Content-Type: application/json" \
  -d '{
    "rule_type": "typo_dict",
    "pattern": "做错事",
    "replacement": "做措辞",
    "description": "疑似错别字",
    "severity": "error",
    "confidence": 0.9
  }'

# 添加政治规则
curl -X POST http://localhost:8000/api/v1/rules/political \
  -H "Content-Type: application/json" \
  -d '{
    "rule_type": "political_rule",
    "pattern": "示例敏感词",
    "replacement": "正确表述",
    "description": "政治表述规范",
    "severity": "error"
  }'

# 添加敏感词
curl -X POST http://localhost:8000/api/v1/rules/sensitive-words \
  -H "Content-Type: application/json" \
  -d '{
    "word": "示例敏感词",
    "category": "advertising",
    "severity": "warning"
  }'

# 更新 AI 插件提示词
curl -X POST http://localhost:8000/api/v1/rules/knowledge/prompt \
  -H "Content-Type: application/json" \
  -d '{
    "system_prompt": "你是一位专业的中文文档校对专家...",
    "version": "1.1.0"
  }'
```

### 插件独立规则服务

每个插件拥有独立的规则服务类：

```
app/services/rule_services/
├── typo_service.py          # TypoRuleService
├── political_service.py     # PoliticalRuleService
├── grammar_service.py       # GrammarRuleService
├── punctuation_service.py   # PunctuationRuleService
├── collocation_service.py   # CollocationRuleService
├── ideology_service.py      # IdeologyRuleService
├── knowledge_service.py     # KnowledgeRuleService
└── sensitive_word_service.py # SensitiveWordService
```

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `LLM_PROVIDER` | zhipu | 大模型提供商：openai / claude |
| `OPENAI_API_KEY` | - | OpenAI API Key |
| `OPENAI_MODEL` | gpt-4o | OpenAI 模型 |
| `CLAUDE_API_KEY` | - | Claude API Key |
| `DATABASE_URL` | postgresql+asyncpg://... | PostgreSQL 连接串 |
| `REDIS_URL` | redis://localhost:6379/0 | Redis 连接串 |
| `MAX_DOCUMENT_CHARS` | 50000 | 最大文档字符数 |
| `PIPELINE_TIMEOUT` | 1200 | 校对超时时间（秒） |
| `LOG_FORMAT` | json | 日志格式：json / text |

完整配置项见 `backend/.env.example`
