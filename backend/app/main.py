from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.routers import agent, chat
from app.database import init_db

app = FastAPI(title="聊天机器人接口")


@app.on_event("startup")
def startup():
    init_db()


# 后端接口：根路径保留旧用法，/api 前缀供生产同源部署时的前端调用
app.include_router(chat.router)
app.include_router(chat.router, prefix="/api")
app.include_router(agent.router)
app.include_router(agent.router, prefix="/api")

# 前端打包产物目录：frontend/dist
DIST_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"

# 静态资源（assets 下的 js / css / 图片）
if DIST_DIR.exists():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount(
            "/assets",
            StaticFiles(directory=assets_dir, html=False),
            name="assets",
        )


@app.get("/{full_path:path}")
def spa_fallback(full_path: str):
    """SPA 兜底：非接口路径一律返回 index.html，保证前端路由刷新不 404。"""
    if full_path.startswith("api/"):
        return JSONResponse({"detail": "Not Found"}, status_code=404)

    if not DIST_DIR.exists():
        return JSONResponse(
            {"detail": "前端产物未构建，请先在 frontend 目录执行 npm run build"},
            status_code=404,
        )

    candidate = DIST_DIR / full_path
    if full_path and candidate.is_file():
        return FileResponse(candidate)

    return FileResponse(DIST_DIR / "index.html")
