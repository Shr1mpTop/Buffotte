import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_bufftracker_client, get_item_kline_processor
from app.integrations.bufftracker import BuffTrackerClient
from app.services.item_kline_refresh import fetch_and_store_kline_via_bufftracker
from app.utils.concurrency import run_sync
from db.item_kline_processor import ItemKlineProcessor


router = APIRouter(prefix="/api/item", tags=["item-kline"])


@router.get("/kline-data/{market_hash_name}")
async def get_item_kline_data(
    market_hash_name: str,
    platform: str = "BUFF",
    type_day: str = "1",
    date_type: int = 3,
    item_kline_processor: ItemKlineProcessor = Depends(get_item_kline_processor),
):
    try:
        kline_data = await item_kline_processor.handle_item_kline_request(
            market_hash_name,
            platform=platform,
            type_day=type_day,
            date_type=date_type,
        )
        return {"success": True, "data": kline_data}
    except HTTPException:
        raise
    except Exception as e:
        logging.exception(f"获取饰品 {market_hash_name} 的 K线数据失败")
        raise HTTPException(status_code=500, detail=f"获取饰品 K线数据失败: {e}")


@router.get("/kline-cached/{market_hash_name}")
async def get_cached_item_kline(
    market_hash_name: str,
    item_kline_processor: ItemKlineProcessor = Depends(get_item_kline_processor),
):
    """快速读取缓存的K线数据，从 item_kline_day 表直接查询。"""
    try:
        cached_data, last_updated = await run_sync(
            item_kline_processor.get_cached_kline_data,
            market_hash_name,
        )
        return {"success": True, "data": cached_data, "source": "cache", "last_updated": last_updated}
    except Exception as e:
        logging.exception(f"读取缓存K线数据失败: {market_hash_name}")
        raise HTTPException(status_code=500, detail=f"读取缓存数据失败: {e}")


@router.post("/kline-refresh/{market_hash_name}")
async def refresh_item_kline(
    market_hash_name: str,
    item_kline_processor: ItemKlineProcessor = Depends(get_item_kline_processor),
    bufftracker_client: BuffTrackerClient = Depends(get_bufftracker_client),
):
    """通过 buff-tracker API 获取最新K线数据并存入数据库。"""
    try:
        is_fresh = await run_sync(item_kline_processor.is_cache_fresh, market_hash_name)
        if is_fresh:
            cached_data, last_updated = await run_sync(
                item_kline_processor.get_cached_kline_data,
                market_hash_name,
            )
            return {"success": True, "data": cached_data, "source": "cache", "last_updated": last_updated}

        result = await fetch_and_store_kline_via_bufftracker(
            market_hash_name,
            item_kline_processor,
            bufftracker_client,
        )
        if result:
            return {"success": True, "data": result, "source": "api"}
        raise HTTPException(status_code=502, detail="获取K线数据失败，外部服务不可用")
    except HTTPException:
        raise
    except Exception as e:
        logging.exception(f"刷新K线数据失败: {market_hash_name}")
        raise HTTPException(status_code=500, detail=f"刷新K线数据失败: {e}")


async def background_fetch_kline(
    name: str,
    item_kline_processor: ItemKlineProcessor,
    bufftracker_client: BuffTrackerClient,
):
    await fetch_and_store_kline_via_bufftracker(name, item_kline_processor, bufftracker_client)
