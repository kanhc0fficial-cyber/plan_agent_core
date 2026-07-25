import uvicorn

from agent_core.config import get_settings

if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        "agent_core.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True,
    )
