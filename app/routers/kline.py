import logging
import subprocess
from datetime import datetime
from pathlib import Path

import pymysql
from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_kline_processor
from db.kline_data_processor import KlineDataProcessor


router = APIRouter(prefix="/api/kline", tags=["kline"])


@router.get("/chart-data")
async def get_chart_data(kline_processor: KlineDataProcessor = Depends(get_kline_processor)):
    """统一的图表数据接口，一次性返回历史K线和预测数据。"""
    conn = None
    try:
        conn = kline_processor.get_db_connection()

        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT timestamp, open_price, high_price, low_price, close_price, volume, turnover
                FROM (
                    SELECT * FROM kline_data_day ORDER BY timestamp DESC LIMIT 1000
                ) AS sub
                ORDER BY timestamp ASC
                """
            )
            rows = cursor.fetchall()

        historical_data = [
            {
                "timestamp": row[0],
                "open": float(row[1]),
                "high": float(row[2]),
                "low": float(row[3]),
                "close": float(row[4]),
                "volume": row[5],
                "turnover": float(row[6]),
            }
            for row in rows
        ]

        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("SELECT * FROM kline_data_prediction ORDER BY date")
            predictions = cursor.fetchall()

        prediction_data = [
            {
                "timestamp": int(datetime.combine(pred["date"], datetime.min.time()).timestamp()),
                "predicted_close_price": (
                    float(pred["predicted_close_price"])
                    if pred["predicted_close_price"] is not None
                    else None
                ),
                "rolling_std_7": (
                    float(pred["rolling_std_7"]) if pred["rolling_std_7"] is not None else None
                ),
            }
            for pred in predictions
        ]

        return {"historical": historical_data, "prediction": prediction_data}
    except pymysql.err.OperationalError as e:
        raise HTTPException(status_code=503, detail=f"数据库不可用: {e}")
    except Exception as e:
        logging.exception("获取图表数据失败")
        raise HTTPException(status_code=500, detail=f"获取图表数据失败: {e}")
    finally:
        if conn and conn.open:
            conn.close()


@router.post("/refresh")
async def refresh_kline_data():
    try:
        base_dir = Path(__file__).resolve().parents[2]
        result = subprocess.run(
            ["python", "-m", "db.kline_data_processor"],
            cwd=base_dir,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode == 0:
            return {"success": True, "message": "数据刷新成功"}
        raise HTTPException(status_code=500, detail=f"数据刷新失败: {result.stderr}")
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="数据刷新超时")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"数据刷新失败: {e}")


@router.get("/latest")
async def get_kline_latest(kline_processor: KlineDataProcessor = Depends(get_kline_processor)):
    """轻量级接口：仅返回 kline_data_day 最新一条记录。"""
    conn = None
    try:
        conn = kline_processor.get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT timestamp, open_price, high_price, low_price, close_price, volume, turnover
                FROM kline_data_day
                ORDER BY timestamp DESC
                LIMIT 1
                """
            )
            row = cursor.fetchone()
            if not row:
                return {"success": True, "data": None}
            return {
                "success": True,
                "data": {
                    "timestamp": row[0],
                    "open": float(row[1]),
                    "high": float(row[2]),
                    "low": float(row[3]),
                    "close": float(row[4]),
                    "volume": row[5],
                    "turnover": float(row[6]),
                },
            }
    except Exception as e:
        logging.exception("获取最新K线数据失败")
        raise HTTPException(status_code=500, detail=f"获取最新数据失败: {e}")
    finally:
        if conn and conn.open:
            conn.close()


@router.get("/market-analysis")
async def get_market_analysis():
    """获取最新的 LLM 大盘分析。"""
    try:
        from db.market_analysis_processor import MarketAnalysisProcessor

        processor = MarketAnalysisProcessor()
        result = processor.get_latest_analysis()
        if result:
            return {
                "success": True,
                "analysis": result["analysis"],
                "date": result["analysis_date"].isoformat() if result["analysis_date"] else None,
            }
        return {"success": True, "analysis": "", "date": None}
    except Exception as e:
        logging.exception("获取市场分析失败")
        raise HTTPException(status_code=500, detail=f"获取市场分析失败: {e}")
