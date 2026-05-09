import logging

from fastapi import APIRouter, HTTPException

from app.utils.serialization import serialize_temporal_fields


router = APIRouter(prefix="/api/skin", tags=["skins"])


@router.get("/trending")
async def get_trending_skins(limit: int = 20):
    """获取热门饰品列表（按提及次数 + 最新更新排序）。"""
    try:
        from db.skin_processor import SkinEntityProcessor

        with SkinEntityProcessor() as proc:
            skins = proc.get_trending_skins(limit=limit)
        for skin in skins:
            serialize_temporal_fields(skin)
        return {"items": skins, "total": len(skins)}
    except Exception as e:
        logging.exception("获取热门饰品失败")
        raise HTTPException(status_code=500, detail=f"获取热门饰品失败: {e}")


@router.get("/search")
async def search_skins(q: str, limit: int = 20):
    """模糊搜索饰品（中文名或英文名）。"""
    if not q or len(q.strip()) < 1:
        raise HTTPException(status_code=400, detail="搜索关键词不能为空")
    try:
        from db.skin_processor import SkinEntityProcessor

        with SkinEntityProcessor() as proc:
            skins = proc.search_skins(q.strip(), limit=limit)
        for skin in skins:
            serialize_temporal_fields(skin)
        return {"items": skins, "total": len(skins)}
    except Exception as e:
        logging.exception("搜索饰品失败")
        raise HTTPException(status_code=500, detail=f"搜索饰品失败: {e}")


@router.get("/{skin_id}/detail")
async def get_skin_detail(skin_id: int):
    """获取单个饰品的详细信息（实体 + 所有平台价格详情）。"""
    try:
        from db.skin_processor import SkinDetailProcessor, SkinEntityProcessor

        with SkinEntityProcessor() as entity_proc:
            entity = entity_proc.get_skin_entity_by_id(skin_id)
            if not entity:
                raise HTTPException(status_code=404, detail="饰品不存在")
            serialize_temporal_fields(entity)

        with SkinDetailProcessor() as detail_proc:
            details = detail_proc.get_skin_detail(skin_id) or []
            if isinstance(details, dict):
                details = [details]
            for detail in details:
                serialize_temporal_fields(detail)

        return {"entity": entity, "details": details}
    except HTTPException:
        raise
    except Exception as e:
        logging.exception(f"获取饰品 {skin_id} 详情失败")
        raise HTTPException(status_code=500, detail=f"获取饰品详情失败: {e}")
