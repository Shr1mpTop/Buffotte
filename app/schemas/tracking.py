from pydantic import BaseModel


class TrackRequest(BaseModel):
    email: str
    market_hash_name: str
