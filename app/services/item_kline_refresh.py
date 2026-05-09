import asyncio
import logging

from app.integrations.bufftracker import BuffTrackerClient
from db.item_kline_processor import ItemKlineProcessor


async def fetch_and_store_kline_via_bufftracker(
    name: str,
    item_kline_processor: ItemKlineProcessor,
    bufftracker_client: BuffTrackerClient,
):
    """
    Fetch item K-line data through buff-tracker and persist parsed rows.

    The container-local Playwright crawler can hit WAF challenges; the external
    API path is the reliable production integration.
    """
    try:
        item_id = item_kline_processor.get_item_id_from_db(name)
        if not item_id:
            logging.error(f"未找到饰品 {name} 的 item_id，跳过K线数据获取。")
            return []

        data = await bufftracker_client.get_item_kline_data(
            name,
            platform="BUFF",
            type_day="1",
            date_type=3,
        )

        if not data.get("success") or not data.get("data"):
            logging.error(f"buff-tracker 返回无效数据: {name}")
            return []

        parsed = item_kline_processor.parse_item_kline_data(
            {"success": True, "data": data["data"]}, name, item_id
        )
        if not parsed:
            logging.warning(f"解析K线数据为空: {name}")
            return []

        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, item_kline_processor._store_parsed_kline, name, parsed)
        logging.info(f"成功为饰品 {name} 获取并存储了 {len(parsed)} 条K线数据。")
        return parsed
    except Exception as e:
        logging.error(f"获取K线数据失败 ({name}): {e}")
        return []
