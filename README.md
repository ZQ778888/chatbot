# 聊天机器人（FastAPI + Vue 3）

前后端分离的聊天机器人项目：`backend/` 是 FastAPI + SQLite（SQLAlchemy 2.x ORM）后端服务，`frontend/` 是 Vue 3 + Vite 前端空工程。

## 项目结构

```
chatbot/
├── backend/                 # 后端（FastAPI + SQLAlchemy）
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI 应用入口，挂载路由与 static 目录
│   │   ├── config.py        # pydantic-settings 配置（读取 .env）
│   │   ├── database.py      # Engine / Session / init_db
│   │   ├── models.py        # ORM 模型 SessionModel / MessageModel
│   │   ├── schemas.py       # 请求体模型 ChatRequest / StudyRequest
│   │   ├── storage.py       # 存储层：事务写入、关键词查询
│   │   └── routers/
│   │       ├── __init__.py
│   │       └── chat.py      # /chat、/chat/stream、/sessions、/study/correct
│   ├── static/
│   │   └── index.html       # 极简网页聊天界面，由 FastAPI 托管
│   ├── tests/               # pytest 用例（17 个，含 ORM / 事务 / 关键词查询）
│   ├── pytest.ini           # testpaths=tests，pythonpath=.（可直接在 backend 下跑 pytest）
│   ├── requirements.txt     # 后端依赖
│   ├── .env.example         # 环境变量模板
│   ├── llm.py               # DeepSeek 客户端封装（流式输出）
│   ├── main.py              # 命令行版聊天入口
│   └── chat.db              # 本地 SQLite 数据库（被 .gitignore 忽略，不提交）
├── frontend/                # 前端（Vue 3 + Vue Router 4 + Pinia）
│   ├── src/
│   │   ├── api/client.js    # fetch 封装（/api 前缀）
│   │   ├── stores/chat.js   # Pinia 会话 / 消息 / Agent 状态
│   │   ├── router/index.js  # 路由（聊天 / 会话列表 / 404）
│   │   ├── views/           # ChatView / SessionsView / NotFoundView
│   │   ├── App.vue
│   │   └── main.js
│   ├── public/
│   ├── index.html
│   ├── vite.config.js       # /api 代理到 127.0.0.1:8000
│   └── package.json
├── README.md
└── .gitignore
```

## 后端启动

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

- 网页聊天界面：http://127.0.0.1:8000/
- Swagger 接口文档：http://127.0.0.1:8000/docs
- `chat.db` 在 `backend/` 目录下生成/读取，必须以 `backend/` 作为工作目录启动

### 后端测试

```bash
cd backend
python -m pytest
```

当前 17 passed。测试通过 `CHATBOT_DB_URL` 指向临时目录下的 SQLite 文件，不会读写本地 `chat.db`。

### 主要接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/chat` | 普通对话，一次事务写入用户消息与回复 |
| POST | `/chat/stream` | 流式输出测试 |
| GET | `/sessions` | 列出所有会话 |
| GET | `/sessions/{session_id}/messages` | 取历史记录，支持 `?keyword=` 模糊查询 |
| DELETE | `/sessions/{session_id}` | 清空会话（级联删除消息） |
| POST | `/study/correct` | 英语句子纠错（模拟返回） |

## 前端启动与部署

### 方式一：前后端分离（开发调试）

后端与前端分别启动，前端通过 Vite 代理访问后端：

```bash
# 终端 1：后端
cd backend
python -m uvicorn app.main:app --reload

# 终端 2：前端
cd frontend
npm install
npm run dev
```

- 前端开发服务器：http://127.0.0.1:5173/
- `/api` 请求由 Vite 代理到 `http://127.0.0.1:8000`（配置见 `frontend/vite.config.js`）

### 方式二：合并部署（后端托管前端产物）

先打包前端，再由 FastAPI 直接托管 `frontend/dist`：

```bash
# 1. 打包前端
cd frontend
npm install
npm run build

# 2. 启动后端（同一端口同时提供接口与页面）
cd ../backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

访问 http://127.0.0.1:8000/ 即可打开页面。后端 `app/main.py` 会把 `frontend/dist` 作为静态资源挂载，
并提供 SPA 兜底路由：非接口路径一律返回 `index.html`，前端路由（如 `/chat/xxx`）刷新不会 404。

> 打包产物 `frontend/dist/` 已被 .gitignore 忽略，不会提交到仓库；部署时需在构建环境执行 `npm run build`。

## 数据库设计 (ER 图)

```mermaid
erDiagram
    SESSIONS {
        TEXT session_id PK
    }
    MESSAGES {
        INTEGER id PK
        TEXT session_id FK
        TEXT role
        TEXT content
    }
    SESSIONS ||--o{ MESSAGES : "包含"
```

### ORM 查询与原生 SQL 对照

数据访问层已从原生 `sqlite3` 换成 **SQLAlchemy 2.x ORM**，表名、字段名与旧库完全一致，原有数据可以直接读取。
`app/models.py` 中 `SessionModel`（`sessions` 表）与 `MessageModel`（`messages` 表）通过 `relationship` 建立一对多关联，
外键上的 `ondelete="CASCADE"` 保证删会话时消息一起清掉。

`app/storage.py` 里取历史记录的那段 ORM 查询：

```python
stmt = (
    select(MessageModel)
    .where(MessageModel.session_id == session_id)
    .order_by(MessageModel.id.asc())
)
rows = db.scalars(stmt).all()
```

它对应的原生 SQL 就是：

```sql
SELECT id, session_id, role, content
FROM messages
WHERE session_id = ?
ORDER BY id ASC;
```

按关键词搜索历史消息时，只是在同一条查询上追加一个 `LIKE` 条件：

```python
stmt = stmt.where(MessageModel.content.contains(keyword))
```

```sql
-- 等价 SQL：接口 GET /sessions/{session_id}/messages?keyword=xxx
SELECT id, session_id, role, content
FROM messages
WHERE session_id = ? AND content LIKE '%xxx%'
ORDER BY id ASC;
```

写入一轮对话时，`add_exchange()` 把「用户消息 + 助手回复」放在**同一个事务**里，对应三条语句：

```sql
INSERT OR IGNORE INTO sessions (session_id) VALUES (?);
INSERT INTO messages (session_id, role, content) VALUES (?, 'user', ?);
INSERT INTO messages (session_id, role, content) VALUES (?, 'assistant', ?);
-- 两条都成功才 COMMIT，任一条失败则 ROLLBACK，不会只留下半轮对话
```
