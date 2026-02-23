from fastapi import APIRouter
from .handlers import webhook_gmail_server

router = APIRouter()
router.include_router(webhook_gmail_server.router, prefix="/gmail", tags=["Gmail"])
#router.include_router(slack.router, prefix="/slack", tags=["Slack"])
