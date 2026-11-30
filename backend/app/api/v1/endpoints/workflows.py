from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from app.dependencies.auth import CurrentUser, CycleManager, SessionDep
from app.models.workflow import SubmissionCycleStatus
from app.schemas.common import ApiResponse, success_response
from app.schemas.workflow import CycleCreate, CycleRead, NotificationRead
from app.services.notification import NotificationService
from app.services.submission_cycle import SubmissionCycleService

router = APIRouter(tags=["Workflows"])


class CycleStatusUpdate(BaseModel):
    status: SubmissionCycleStatus


@router.get("/submission-cycles", response_model=ApiResponse[list[CycleRead]])
async def list_cycles(
    session: SessionDep, current_user: CurrentUser
) -> ApiResponse[list[CycleRead]]:
    return success_response(await SubmissionCycleService(session).list_cycles(current_user))


@router.post("/submission-cycles", response_model=ApiResponse[CycleRead])
async def create_cycle(
    payload: CycleCreate, session: SessionDep, manager: CycleManager
) -> ApiResponse[CycleRead]:
    return success_response(await SubmissionCycleService(session).create(payload, manager))


@router.patch("/submission-cycles/{cycle_id}", response_model=ApiResponse[CycleRead])
async def update_cycle(
    cycle_id: UUID, payload: CycleStatusUpdate, session: SessionDep, manager: CycleManager
) -> ApiResponse[CycleRead]:
    return success_response(
        await SubmissionCycleService(session).set_status(cycle_id, payload.status, manager)
    )


@router.post("/submission-cycles/{cycle_id}/reminders", response_model=ApiResponse[dict[str, int]])
async def send_cycle_reminders(
    cycle_id: UUID, session: SessionDep, manager: CycleManager
) -> ApiResponse[dict[str, int]]:
    return success_response(
        {"recipients": await SubmissionCycleService(session).send_reminders(cycle_id, manager)}
    )


@router.get("/notifications", response_model=ApiResponse[list[NotificationRead]])
async def list_notifications(
    session: SessionDep, current_user: CurrentUser, unread_only: bool = False
) -> ApiResponse[list[NotificationRead]]:
    items = await NotificationService(session).list_for_user(
        current_user.id, unread_only=unread_only
    )
    return success_response([NotificationRead.model_validate(item) for item in items])


@router.post("/notifications/{notification_id}/read", response_model=ApiResponse[NotificationRead])
async def read_notification(
    notification_id: UUID, session: SessionDep, current_user: CurrentUser
) -> ApiResponse[NotificationRead]:
    return success_response(
        NotificationRead.model_validate(
            await NotificationService(session).mark_read(notification_id, current_user.id)
        )
    )


@router.post("/notifications/read-all", response_model=ApiResponse[dict[str, bool]])
async def read_all_notifications(
    session: SessionDep, current_user: CurrentUser
) -> ApiResponse[dict[str, bool]]:
    await NotificationService(session).mark_all_read(current_user.id)
    return success_response({"ok": True})
