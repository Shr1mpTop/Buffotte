import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_trade_notes_processor
from app.schemas.trade_notes import TradeNoteRequest
from app.utils.concurrency import run_sync
from db.trade_notes_processor import TradeNotesProcessor


router = APIRouter(prefix="/api/trade-notes", tags=["trade-notes"])


@router.get("/{email}/positions")
async def get_trade_note_positions(
    email: str,
    trade_notes_processor: TradeNotesProcessor = Depends(get_trade_notes_processor),
):
    """获取买卖笔记聚合仓位。"""
    try:
        positions = await run_sync(trade_notes_processor.list_positions, email)
        return {"success": True, "data": positions}
    except Exception as e:
        logging.exception("获取买卖笔记仓位失败")
        raise HTTPException(status_code=500, detail=f"获取买卖笔记仓位失败: {e}")


@router.get("/{email}/entries")
async def get_trade_note_entries(
    email: str,
    market_hash_name: Optional[str] = None,
    trade_notes_processor: TradeNotesProcessor = Depends(get_trade_notes_processor),
):
    """获取买卖笔记流水。"""
    try:
        entries = await run_sync(trade_notes_processor.list_entries, email, market_hash_name)
        return {"success": True, "data": entries}
    except Exception as e:
        logging.exception("获取买卖笔记流水失败")
        raise HTTPException(status_code=500, detail=f"获取买卖笔记流水失败: {e}")


@router.post("")
async def add_trade_note_entry(
    request: TradeNoteRequest,
    trade_notes_processor: TradeNotesProcessor = Depends(get_trade_notes_processor),
):
    """新增买入/卖出流水。"""
    try:
        result = await run_sync(trade_notes_processor.add_entry, request.dict())
        if result.get("success"):
            return result
        raise HTTPException(status_code=400, detail=result.get("message", "新增失败"))
    except HTTPException:
        raise
    except Exception as e:
        logging.exception("新增买卖笔记失败")
        raise HTTPException(status_code=500, detail=f"新增买卖笔记失败: {e}")


@router.delete("/{email}/entries/{entry_id}")
async def delete_trade_note_entry(
    email: str,
    entry_id: int,
    trade_notes_processor: TradeNotesProcessor = Depends(get_trade_notes_processor),
):
    """删除一条买卖流水。"""
    try:
        deleted = await run_sync(trade_notes_processor.delete_entry, email, entry_id)
        if deleted:
            return {"success": True}
        raise HTTPException(status_code=404, detail="记录不存在或无权删除")
    except HTTPException:
        raise
    except Exception as e:
        logging.exception("删除买卖笔记失败")
        raise HTTPException(status_code=500, detail=f"删除买卖笔记失败: {e}")
