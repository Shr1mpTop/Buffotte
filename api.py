import asyncio
import logging
import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.dependencies import (
    get_profit_processor,
    get_trade_notes_processor,
    get_user_actions,
    get_user_manager,
)
from app.routers.auth import router as auth_router
from app.routers.bufftracker import router as bufftracker_router
from app.routers.item_kline import router as item_kline_router
from app.routers.item_prices import router as item_prices_router
from app.routers.kline import router as kline_router
from app.routers.news import router as news_router
from app.routers.profit import router as profit_router
from app.routers.skins import router as skins_router
from app.routers.system import router as system_router
from app.routers.tracking import router as tracking_router
from app.routers.trade_notes import router as trade_notes_router
from app.routers.users import router as users_router
from app.services.profit_analysis import _current_price_nodes, _estimate_future_bidding_node


logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Best-effort schema bootstrap without making module import require MySQL."""
    loop = asyncio.get_running_loop()

    def _ensure_tables():
        bootstrappers = [
            ("用户表", get_user_manager().create_user_table),
            ("追踪表", get_user_actions().create_track_table),
            ("利润表", get_profit_processor().ensure_tables),
            ("买卖笔记表", get_trade_notes_processor().ensure_tables),
        ]
        for label, bootstrap in bootstrappers:
            try:
                bootstrap()
            except Exception:
                logging.exception("%s初始化失败，服务将继续启动", label)

    try:
        await loop.run_in_executor(None, _ensure_tables)
    except Exception:
        logging.exception("核心数据表初始化失败，服务将继续启动并在请求时返回具体错误")

    yield


app = FastAPI(lifespan=lifespan)

# 挂载在线文档 Wiki
from wiki import mount_wiki

mount_wiki(app)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    response = await call_next(request)
    logging.info(f"{request.method} {request.url.path} → {response.status_code}")
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logging.error(f"Unhandled exception while processing {request.method} {request.url} - {exc}")
    logging.error(traceback.format_exc())
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


_profit_tables_ensured = False


@app.middleware("http")
async def ensure_profit_tables(request: Request, call_next):
    global _profit_tables_ensured
    if not _profit_tables_ensured:
        try:
            get_profit_processor().ensure_tables()
            _profit_tables_ensured = True
        except Exception:
            pass
    return await call_next(request)


app.include_router(auth_router)
app.include_router(bufftracker_router)
app.include_router(system_router)
app.include_router(users_router)
app.include_router(kline_router)
app.include_router(news_router)
app.include_router(item_prices_router)
app.include_router(item_kline_router)
app.include_router(tracking_router)
app.include_router(trade_notes_router)
app.include_router(skins_router)
app.include_router(profit_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
