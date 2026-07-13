from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
import os

from app.schemas.agent import AgentRequest, AgentResponse
from app.services.support import SupportAgentService
from app.utils.dependencies import get_support_service

router = APIRouter()


@router.get("/")
async def get_index() -> FileResponse:
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "index.html")
    return FileResponse(path)


@router.post("/agent/respond", response_model=AgentResponse)
async def respond(
    request: AgentRequest,
    service: SupportAgentService = Depends(get_support_service),
) -> AgentResponse:
    return await service.respond(request)

