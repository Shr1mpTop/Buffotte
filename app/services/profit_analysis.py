import math
from typing import Any

from db.profit_processor import ProfitProcessor


def _positive_float(value):
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if result <= 0 or not math.isfinite(result):
        return None
    return result


def _positive_price_from_row(row, keys):
    """Return the first explicitly provided positive price without masking a zero."""
    for key in keys:
        if key not in row:
            continue
        value = row.get(key)
        if value is None or value == "":
            continue
        return _positive_float(value)
    return None


def _extract_price_rows(price_payload):
    if not isinstance(price_payload, dict):
        return []

    data = price_payload.get("data", [])
    if isinstance(data, dict):
        if isinstance(data.get("data"), list):
            data = data["data"]
        elif isinstance(data.get("items"), list):
            data = data["items"]
        else:
            data = list(data.values())

    if not isinstance(data, list):
        return []

    return [row for row in data if isinstance(row, dict)]


def _make_price_node(node_id, label, price, row=None, count_key=None, source="live"):
    row = row or {}
    platform = row.get("platform") or "BUFF"
    count = row.get(count_key) if count_key else None
    return {
        "id": node_id,
        "label": label,
        "price": round(price, 2),
        "platform": platform,
        "platform_key": ProfitProcessor.normalize_platform(platform),
        "count": count,
        "source": source,
    }


def _current_price_nodes(price_rows, fallback_sell=None, fallback_bid=None):
    sell_candidates = []
    bid_candidates = []

    for row in price_rows:
        platform = str(row.get("platform") or "")
        if platform.strip().lower().startswith("steam"):
            continue

        sell_price = _positive_price_from_row(row, ("sellPrice", "sell_price", "price"))
        bidding_price = _positive_price_from_row(
            row,
            ("biddingPrice", "buyPrice", "buy_price"),
        )

        if sell_price:
            sell_candidates.append((sell_price, row))
        if bidding_price:
            bid_candidates.append((bidding_price, row))

    lowest_sell = min(sell_candidates, key=lambda item: item[0], default=None)
    highest_sell = max(sell_candidates, key=lambda item: item[0], default=None)
    lowest_bid = min(bid_candidates, key=lambda item: item[0], default=None)
    highest_bid = max(bid_candidates, key=lambda item: item[0], default=None)

    lowest_sell_node = (
        _make_price_node("current_lowest_sell", "最低卖价", lowest_sell[0], lowest_sell[1], "sellCount")
        if lowest_sell
        else None
    )
    lowest_bid_node = (
        _make_price_node("current_lowest_bidding", "最低求购", lowest_bid[0], lowest_bid[1], "biddingCount")
        if lowest_bid
        else None
    )
    highest_sell_node = (
        _make_price_node("current_highest_sell", "最高卖价", highest_sell[0], highest_sell[1], "sellCount")
        if highest_sell
        else None
    )
    highest_bid_node = (
        _make_price_node("current_highest_bidding", "最高求购", highest_bid[0], highest_bid[1], "biddingCount")
        if highest_bid
        else None
    )

    if not lowest_sell_node and fallback_sell:
        lowest_sell_node = _make_price_node("current_lowest_sell", "最低卖价", fallback_sell, source="cache")
    if not highest_sell_node and fallback_sell:
        highest_sell_node = _make_price_node("current_highest_sell", "最高卖价", fallback_sell, source="cache")
    if not lowest_bid_node and fallback_bid:
        lowest_bid_node = _make_price_node("current_lowest_bidding", "最低求购", fallback_bid, source="cache")
    if not highest_bid_node and fallback_bid:
        highest_bid_node = _make_price_node("current_highest_bidding", "最高求购", fallback_bid, source="cache")

    return lowest_bid_node, lowest_sell_node, highest_bid_node, highest_sell_node


def _estimate_future_bidding_node(predicted_sell, current_sell_node, current_highest_bid_node):
    if not current_sell_node or not current_highest_bid_node:
        return None

    current_sell = _positive_float(current_sell_node.get("price"))
    current_bid = _positive_float(current_highest_bid_node.get("price"))
    if not current_sell or not current_bid:
        return None

    bid_to_sell_ratio = min(current_bid / current_sell, 1.0)
    if bid_to_sell_ratio <= 0:
        return None

    predicted_bid = round(predicted_sell * bid_to_sell_ratio, 2)
    node = _make_price_node(
        "future_predicted_bidding",
        "预测求购",
        predicted_bid,
        current_highest_bid_node,
        "count",
        source="estimated_from_spread",
    )
    node["estimation_ratio"] = round(bid_to_sell_ratio, 4)
    return node


def latest_cached_price_pair(profit_processor: ProfitProcessor, market_hash_name: str) -> tuple[Any, Any]:
    conn = None
    try:
        conn = profit_processor.get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT price, buy_price FROM item_kline_day "
                "WHERE market_hash_name = %s "
                "ORDER BY timestamp DESC LIMIT 1",
                (market_hash_name,),
            )
            row = cursor.fetchone()
            if not row:
                return None, None
            return _positive_float(row[0]), _positive_float(row[1])
    finally:
        if conn:
            conn.close()
