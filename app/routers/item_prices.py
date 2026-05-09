import logging

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_item_crawler
from crawler.item_price import DailyKlineCrawler


router = APIRouter(prefix="/api", tags=["item-prices"])


def _format_price_point(price_point):
    timestamp = int(price_point[0])
    price = float(price_point[1])
    sell_count = int(price_point[2])
    buy_price = float(price_point[3])
    buy_count = int(price_point[4])
    turnover = float(price_point[5]) if price_point[5] is not None else 0
    volume = int(price_point[6]) if price_point[6] is not None else 0
    total_count = int(price_point[7]) if isinstance(price_point[7], str) else price_point[7]
    return {
        "timestamp": timestamp,
        "price": price,
        "sell_count": sell_count,
        "buy_price": buy_price,
        "buy_count": buy_count,
        "turnover": turnover,
        "volume": volume,
        "total_count": total_count,
    }


def _fetch_price_data(item_id: str, item_crawler: DailyKlineCrawler):
    item_data = item_crawler.fetch_item_details(item_id)
    if not item_data:
        raise HTTPException(status_code=404, detail="无法获取饰品数据")
    if not item_data.get("success"):
        raise HTTPException(status_code=400, detail=f"API返回错误: {item_data.get('errorMsg', '未知错误')}")
    price_data = item_data.get("data", [])
    if not price_data:
        raise HTTPException(status_code=404, detail="无价格数据")
    return price_data


@router.get("/item-price/{item_id}")
async def get_item_price(
    item_id: str,
    item_crawler: DailyKlineCrawler = Depends(get_item_crawler),
):
    """获取饰品实时价格数据（BUFF平台）。"""
    try:
        latest_price = _fetch_price_data(item_id, item_crawler)[-1]
        try:
            formatted = _format_price_point(latest_price)
        except (IndexError, ValueError, TypeError) as e:
            logging.error(f"数据解析失败: {latest_price}, 错误: {e}")
            raise HTTPException(status_code=500, detail="价格数据格式错误")

        return {
            "success": True,
            "data": [
                {
                    "platform": "BUFF",
                    "sellPrice": formatted["price"],
                    "sellCount": formatted["sell_count"],
                    "biddingPrice": formatted["buy_price"],
                    "biddingCount": formatted["buy_count"],
                    "turnover": formatted["turnover"],
                    "volume": formatted["volume"],
                    "totalCount": formatted["total_count"],
                    "updateTime": formatted["timestamp"],
                }
            ],
        }
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"获取饰品价格失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取饰品价格失败: {str(e)}")


@router.get("/item-price-history/{item_id}")
async def get_item_price_history(
    item_id: str,
    item_crawler: DailyKlineCrawler = Depends(get_item_crawler),
):
    """获取饰品历史价格数据（用于K线图）。"""
    try:
        formatted_data = []
        for price_point in _fetch_price_data(item_id, item_crawler):
            try:
                formatted_data.append(_format_price_point(price_point))
            except (IndexError, ValueError, TypeError) as e:
                logging.warning(f"跳过无效数据点: {price_point}, 错误: {e}")
                continue
        return {"success": True, "data": formatted_data}
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"获取饰品历史价格失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取饰品历史价格失败: {str(e)}")
