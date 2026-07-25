from fastapi import APIRouter

from agent_core.api import (
    agent,
    attachments,
    events,
    health,
    notes,
    observations,
    outbox,
    plans,
    reminders,
    sessions,
    tasks,
)

api_router = APIRouter(prefix="/v1")
for route in (
    health.router,
    agent.router,
    attachments.router,
    events.router,
    notes.router,
    plans.router,
    tasks.router,
    observations.router,
    reminders.router,
    sessions.router,
    outbox.router,
):
    api_router.include_router(route)
