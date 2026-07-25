from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

from agent_core.api.router import api_router
from agent_core.config import get_settings
from agent_core.db.engine import engine, initialize_database
from agent_core.logging import configure_logging
from agent_core.scheduler.worker import SchedulerWorker
from agent_core.services import ConflictError, NotFoundError

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_database()
    scheduler = SchedulerWorker(settings)
    if settings.scheduler_enabled:
        await scheduler.start()
    app.state.scheduler_running = scheduler.running
    try:
        yield
    finally:
        await scheduler.stop()
        app.state.scheduler_running = False
        await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Personal planning, execution tracking, and reminder agent core",
    lifespan=lifespan,
)
app.include_router(api_router)


@app.exception_handler(NotFoundError)
async def not_found_handler(_request: Request, exc: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ConflictError)
async def conflict_handler(_request: Request, exc: ConflictError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.get("/", include_in_schema=False)
async def root():
    return {"name": settings.app_name, "docs": "/docs", "debug": "/debug"}


@app.get("/debug", response_class=HTMLResponse, include_in_schema=False)
async def debug_page():
    return """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>Personal Agent Core</title>
<style>body{font-family:system-ui;max-width:980px;margin:40px auto;padding:0 20px;color:#17202a}
button{padding:8px 12px}pre{background:#f4f6f7;padding:16px;border-radius:8px;
overflow:auto}</style></head>
<body><h1>Personal Agent Core 调试页</h1><p><a href="/docs">打开 API 文档</a></p>
<button onclick="loadOutbox()">刷新待执行命令</button><pre id="outbox">尚未读取</pre>
<script>async function loadOutbox(){const r=await fetch('/v1/outbox/commands');
const data=JSON.stringify(await r.json(),null,2);
document.getElementById('outbox').textContent=data}loadOutbox()</script>
</body></html>"""
