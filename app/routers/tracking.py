import asyncio

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_bufftracker_client, get_item_kline_processor, get_user_actions
from app.integrations.bufftracker import BuffTrackerClient
from app.routers.item_kline import background_fetch_kline
from app.schemas.tracking import TrackRequest
from app.utils.concurrency import run_sync
from db.item_kline_processor import ItemKlineProcessor
from db.user_actions import UserActions


router = APIRouter(prefix="/api/track", tags=["tracking"])


@router.post("/add")
async def add_track(
    request: TrackRequest,
    user_actions: UserActions = Depends(get_user_actions),
    item_kline_processor: ItemKlineProcessor = Depends(get_item_kline_processor),
    bufftracker_client: BuffTrackerClient = Depends(get_bufftracker_client),
):
    result = await run_sync(
        user_actions.add_track_item,
        request.email,
        request.market_hash_name,
    )
    if result["success"]:
        asyncio.create_task(
            background_fetch_kline(
                request.market_hash_name,
                item_kline_processor,
                bufftracker_client,
            )
        )
        return result
    raise HTTPException(status_code=400, detail=result["message"])


@router.get("/list/{email}")
async def get_tracked_items(
    email: str,
    user_actions: UserActions = Depends(get_user_actions),
):
    result = user_actions.get_tracked_items_by_email(email)
    if result["success"]:
        return result["data"]
    raise HTTPException(status_code=400, detail=result["message"])


@router.post("/remove")
async def remove_track(
    request: TrackRequest,
    user_actions: UserActions = Depends(get_user_actions),
):
    result = user_actions.remove_track_item(request.email, request.market_hash_name)
    if result["success"]:
        return result
    raise HTTPException(status_code=400, detail=result["message"])
