from typing import Optional

from pydantic import BaseModel


class TradeNoteRequest(BaseModel):
    email: str
    market_hash_name: str
    item_name: Optional[str] = None
    side: str
    platform: str = "BUFF"
    trade_date: Optional[str] = None
    quantity: float
    unit_price: float
    note: Optional[str] = None
