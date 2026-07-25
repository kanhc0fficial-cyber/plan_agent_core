import httpx

from agent_core.config import get_settings
from agent_core.db.session import get_db_session
from agent_core.main import app


async def test_task_and_session_api(db):
    async def override_db():
        try:
            yield db
            await db.commit()
        except Exception:
            await db.rollback()
            raise

    app.dependency_overrides[get_db_session] = override_db
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            session_response = await client.post(
                "/v1/sessions", json={"title": "API test", "channel": "app"}
            )
            assert session_response.status_code == 201
            task_response = await client.post(
                "/v1/tasks",
                json={"title": "API 任务", "status": "ready", "priority": "normal"},
            )
            assert task_response.status_code == 201
            task_id = task_response.json()["id"]
            status_response = await client.post(
                f"/v1/tasks/{task_id}/status", json={"status": "completed"}
            )
            assert status_response.json()["progress"] == 100
    finally:
        app.dependency_overrides.clear()


async def test_agent_without_key_returns_503(db):
    async def override_db():
        yield db

    app.dependency_overrides[get_db_session] = override_db
    get_settings().llm_api_key = None
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post("/v1/agent/turn", json={"text": "查看今天任务"})
            assert response.status_code == 503
    finally:
        app.dependency_overrides.clear()
