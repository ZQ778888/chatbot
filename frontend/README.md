# frontend（Vue 3 + Vite）

聊天机器人前端界面：Vue 3 + Vue Router 4 + Pinia。

## 目录结构

```
src/
├── api/client.js        # 封装 fetch 请求（BASE 可用 VITE_API_BASE 覆盖，默认 /api）
├── stores/chat.js       # Pinia：sessions / messages / loading / error / steps / sources
├── router/index.js      # 路由：/chat/:sessionId?、/sessions、404
├── views/
│   ├── ChatView.vue     # 聊天气泡、输入框、Agent 开关、steps 与 sources 展示
│   ├── SessionsView.vue # 会话列表
│   └── NotFoundView.vue # 404 页面
├── App.vue              # 顶部导航 + <router-view />
└── main.js              # 注册 Pinia 与路由
```

## 开发运行

```bash
npm install
npm run dev
```

开发服务器默认 http://127.0.0.1:5173/，`/api` 请求由 Vite 代理到 `http://127.0.0.1:8000`（见 `vite.config.js`）。

## 打包

```bash
npm run build
```

产物输出到 `frontend/dist/`（已被 .gitignore 忽略），可由后端 FastAPI 直接托管。

## 环境变量

- `VITE_API_BASE`：后端接口前缀，缺省为 `/api`。
