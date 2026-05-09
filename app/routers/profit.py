import logging

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_bufftracker_client, get_profit_processor, get_user_actions
from app.integrations.bufftracker import BuffTrackerClient
from app.services.profit_analysis import (
    _current_price_nodes,
    _estimate_future_bidding_node,
    _extract_price_rows,
    _make_price_node,
    _positive_float,
    latest_cached_price_pair,
)
from app.utils.concurrency import run_sync
from db.profit_processor import ProfitProcessor
from db.user_actions import UserActions


router = APIRouter(prefix="/api/profit", tags=["profit"])


@router.get("/platform-fees")
async def get_platform_fees(
    profit_processor: ProfitProcessor = Depends(get_profit_processor),
):
    """获取所有平台的费率配置。"""
    try:
        fees = profit_processor.get_all_platform_fees()
        for fee in fees:
            for key, value in fee.items():
                if hasattr(value, "__float__"):
                    fee[key] = float(value)
        return {"success": True, "data": fees}
    except Exception as e:
        logging.exception("获取平台费率失败")
        raise HTTPException(status_code=500, detail=f"获取平台费率失败: {e}")


@router.get("/calculate")
async def calculate_profit(
    buy_price: float,
    sell_price: float,
    sell_platform: str = "BUFF",
    hold_days: int = 7,
    profit_processor: ProfitProcessor = Depends(get_profit_processor),
):
    """计算搬砖利润（指定平台费率）。"""
    try:
        result = profit_processor.calc_profit_for_platform(
            buy_price=buy_price,
            sell_price=sell_price,
            sell_platform=sell_platform,
            hold_days=hold_days,
        )
        if not result:
            raise HTTPException(status_code=404, detail=f"未找到平台 {sell_platform} 的费率配置")
        return {"success": True, "data": result}
    except HTTPException:
        raise
    except Exception as e:
        logging.exception("利润计算失败")
        raise HTTPException(status_code=500, detail=f"利润计算失败: {e}")


@router.get("/calculate-all")
async def calculate_profit_all_platforms(
    buy_price: float,
    sell_price: float,
    hold_days: int = 7,
    profit_processor: ProfitProcessor = Depends(get_profit_processor),
):
    """计算在所有平台卖出的利润对比。"""
    try:
        results = profit_processor.calc_all_platforms_profit(
            buy_price=buy_price,
            sell_price=sell_price,
            hold_days=hold_days,
        )
        return {"success": True, "data": results}
    except Exception as e:
        logging.exception("利润计算失败")
        raise HTTPException(status_code=500, detail=f"利润计算失败: {e}")


@router.get("/predict/{market_hash_name}")
async def predict_item_profit(
    market_hash_name: str,
    hold_days: int = 7,
    profit_processor: ProfitProcessor = Depends(get_profit_processor),
    bufftracker_client: BuffTrackerClient = Depends(get_bufftracker_client),
):
    """预测指定饰品 7 天后的价格，并计算各平台卖出利润。"""
    try:
        from models.item_price_predictor import predict_item_7d_range

        prediction = predict_item_7d_range(market_hash_name)
        if not prediction:
            raise HTTPException(
                status_code=404,
                detail=f"无法预测 {market_hash_name}（数据不足，至少需要 {60} 天K线数据）",
            )

        cached_sell_price = None
        cached_bidding_price = None
        try:
            cached_sell_price, cached_bidding_price = latest_cached_price_pair(
                profit_processor,
                market_hash_name,
            )
        except Exception:
            logging.exception(f"读取 {market_hash_name} 最新缓存价格失败")

        live_price_rows = []
        try:
            live_price_rows = _extract_price_rows(await bufftracker_client.get_price(market_hash_name))
        except Exception:
            logging.exception(f"读取 {market_hash_name} 实时多平台价格失败")

        (
            current_lowest_bidding_node,
            current_lowest_sell_node,
            current_highest_bidding_node,
            current_highest_sell_node,
        ) = _current_price_nodes(
            live_price_rows,
            fallback_sell=cached_sell_price,
            fallback_bid=cached_bidding_price,
        )

        predicted_sell_price = _positive_float(prediction["predicted"])
        future_predicted_sell_node = (
            _make_price_node(
                "future_predicted_sell",
                "预测卖价",
                predicted_sell_price,
                {"platform": "BUFF"},
                source="lgbm",
            )
            if predicted_sell_price
            else None
        )
        future_predicted_bidding_node = (
            _estimate_future_bidding_node(
                predicted_sell_price,
                current_lowest_sell_node,
                current_highest_bidding_node,
            )
            if predicted_sell_price
            else None
        )

        buy_nodes = [node for node in [current_lowest_bidding_node, current_lowest_sell_node] if node]
        sell_nodes = [node for node in [future_predicted_bidding_node, future_predicted_sell_node] if node]
        profit_paths = profit_processor.calc_profit_paths(
            buy_nodes=buy_nodes,
            sell_nodes=sell_nodes,
            hold_days=hold_days,
        )
        current_profit_paths = profit_processor.calc_profit_paths(
            buy_nodes=buy_nodes,
            sell_nodes=[node for node in [current_highest_bidding_node, current_highest_sell_node] if node],
            hold_days=hold_days,
        )

        current_price = current_lowest_sell_node.get("price") if current_lowest_sell_node else None
        profit_by_platform = {}
        if current_price and predicted_sell_price:
            profit_by_platform = profit_processor.calc_all_platforms_profit(
                buy_price=current_price,
                sell_price=predicted_sell_price,
                hold_days=hold_days,
            )

        return {
            "success": True,
            "data": {
                "market_hash_name": market_hash_name,
                "current_price": current_price,
                "current_lowest_bidding_price": (
                    current_lowest_bidding_node.get("price") if current_lowest_bidding_node else None
                ),
                "current_lowest_sell_price": current_price,
                "current_highest_bidding_price": (
                    current_highest_bidding_node.get("price") if current_highest_bidding_node else None
                ),
                "current_highest_sell_price": (
                    current_highest_sell_node.get("price") if current_highest_sell_node else None
                ),
                "predicted_highest_bidding_price": (
                    future_predicted_bidding_node.get("price") if future_predicted_bidding_node else None
                ),
                "predicted_price_7d": predicted_sell_price,
                "predicted_lower": prediction["lower"],
                "predicted_upper": prediction["upper"],
                "confidence": prediction["confidence"],
                "price_nodes": {
                    "current_lowest_bidding": current_lowest_bidding_node,
                    "current_lowest_sell": current_lowest_sell_node,
                    "current_highest_bidding": current_highest_bidding_node,
                    "current_highest_sell": current_highest_sell_node,
                    "future_predicted_bidding": future_predicted_bidding_node,
                    "future_predicted_sell": future_predicted_sell_node,
                },
                "profit_paths": profit_paths,
                "best_path": profit_paths[0] if profit_paths else None,
                "current_profit_paths": current_profit_paths,
                "best_current_path": current_profit_paths[0] if current_profit_paths else None,
                "profit_by_platform": profit_by_platform,
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        logging.exception(f"预测饰品 {market_hash_name} 利润失败")
        raise HTTPException(status_code=500, detail=f"预测失败: {e}")


@router.get("/tracked/{email}")
async def get_tracked_items_profit(
    email: str,
    user_actions: UserActions = Depends(get_user_actions),
    profit_processor: ProfitProcessor = Depends(get_profit_processor),
):
    """获取用户所有追踪饰品的预测利润。"""
    try:
        tracked_result = await run_sync(user_actions.get_tracked_items_by_email, email)
        if not tracked_result.get("success"):
            raise HTTPException(status_code=400, detail=tracked_result.get("message", "获取追踪列表失败"))

        items = tracked_result["data"]
        if not items:
            return {"success": True, "data": []}

        from models.item_price_predictor import batch_predict_items

        names = [item["market_hash_name"] for item in items]
        predicted_prices = await run_sync(batch_predict_items, names)
        items_with_profit = await run_sync(
            profit_processor.get_tracked_items_with_profit,
            email,
            predicted_prices,
        )

        for item in items_with_profit:
            for key, value in item.items():
                if hasattr(value, "__float__") and not isinstance(value, (int, float, type(None), bool)):
                    item[key] = float(value)
            if item.get("profit_by_platform"):
                for platform_data in item["profit_by_platform"].values():
                    for key, value in platform_data.items():
                        if hasattr(value, "__float__"):
                            platform_data[key] = float(value)

        return {"success": True, "data": items_with_profit}
    except HTTPException:
        raise
    except Exception as e:
        logging.exception("获取追踪饰品利润失败")
        raise HTTPException(status_code=500, detail=f"获取追踪利润失败: {e}")
