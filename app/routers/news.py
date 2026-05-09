import logging
from datetime import datetime
from typing import Optional

import pymysql
import pytz
from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_user_manager
from db.user_manager import UserManager


router = APIRouter(prefix="/api", tags=["news"])


@router.get("/summary/latest")
async def get_latest_summary(user_manager: UserManager = Depends(get_user_manager)):
    conn = None
    try:
        conn = user_manager.get_db_connection()
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            today_utc8 = datetime.now(pytz.timezone("Asia/Shanghai")).date()
            cursor.execute(
                """
                SELECT id, summary FROM summary
                WHERE summary_date = %s
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (today_utc8,),
            )
            result = cursor.fetchone()
            if not result:
                cursor.execute("SELECT id, summary FROM summary ORDER BY created_at DESC LIMIT 1")
                result = cursor.fetchone()
            if result:
                return {"summary": result["summary"], "summary_id": result["id"]}
            raise HTTPException(status_code=404, detail="未找到摘要")
    except pymysql.err.OperationalError as e:
        raise HTTPException(status_code=503, detail=f"数据库不可用: {e}")
    except Exception as e:
        logging.exception("获取最新摘要失败")
        raise HTTPException(status_code=500, detail=f"获取最新摘要失败: {e}")
    finally:
        if conn and conn.open:
            conn.close()


@router.get("/news")
async def get_news(
    page: int = 1,
    size: int = 10,
    summary_id: Optional[int] = None,
    category: Optional[str] = None,
    days: Optional[int] = None,
    user_manager: UserManager = Depends(get_user_manager),
):
    conn = None
    try:
        conn = user_manager.get_db_connection()
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            conditions = []
            params = []
            if category:
                conditions.append("category = %s")
                params.append(category)
            if days:
                conditions.append("publish_time >= DATE_SUB(NOW(), INTERVAL %s DAY)")
                params.append(days)
            where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""

            offset = (page - 1) * size
            cursor.execute(
                f"SELECT id, title, url, source, publish_time, summary as preview, category "
                f"FROM news {where_clause} ORDER BY publish_time DESC LIMIT %s OFFSET %s",
                (*params, size, offset),
            )
            news_list = cursor.fetchall()

            highlighted_news_ids = set()
            if summary_id:
                cursor.execute(
                    "SELECT news_id FROM summary_news_association WHERE summary_id = %s",
                    (summary_id,),
                )
                highlighted_news_ids = {row["news_id"] for row in cursor.fetchall()}

            for news in news_list:
                news["highlighted"] = news["id"] in highlighted_news_ids

            cursor.execute(f"SELECT COUNT(*) as total FROM news {where_clause}", params)
            total = cursor.fetchone()["total"]

            return {"items": news_list, "total": total, "page": page, "size": size}
    except pymysql.err.OperationalError as e:
        logging.error(f"Database operational error in get_news: {e}")
        raise HTTPException(status_code=503, detail=f"数据库不可用: {e}")
    except Exception as e:
        logging.exception("获取新闻列表失败")
        raise HTTPException(status_code=500, detail=f"获取新闻列表失败: {e}")
    finally:
        if conn and conn.open:
            conn.close()


@router.get("/news/stats")
async def get_news_stats(user_manager: UserManager = Depends(get_user_manager)):
    """新闻数据看板统计：分类分布、来源 Top、时间线、总数等。"""
    conn = None
    try:
        conn = user_manager.get_db_connection()
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("SELECT COUNT(*) as total FROM news")
            total = cursor.fetchone()["total"]

            cursor.execute(
                "SELECT IFNULL(category, '未分类') as category, COUNT(*) as count "
                "FROM news GROUP BY category ORDER BY count DESC"
            )
            category_dist = cursor.fetchall()

            cursor.execute(
                "SELECT source, COUNT(*) as count FROM news "
                "WHERE source IS NOT NULL AND source != '' "
                "GROUP BY source ORDER BY count DESC LIMIT 8"
            )
            source_top = cursor.fetchall()

            cursor.execute(
                "SELECT DATE(publish_time) as day, COUNT(*) as count "
                "FROM news WHERE publish_time >= DATE_SUB(NOW(), INTERVAL 7 DAY) "
                "AND publish_time <= NOW() "
                "GROUP BY DATE(publish_time) ORDER BY day"
            )
            daily_trend = cursor.fetchall()

            cursor.execute(
                "SELECT MAX(publish_time) as latest, MIN(publish_time) as earliest "
                "FROM news WHERE publish_time BETWEEN '2020-01-01' AND '2030-01-01'"
            )
            time_range = cursor.fetchone()

            cursor.execute(
                "SELECT DISTINCT category FROM news WHERE category IS NOT NULL AND category != '' ORDER BY category"
            )
            categories = [row["category"] for row in cursor.fetchall()]

            return {
                "total": total,
                "category_distribution": category_dist,
                "source_top": source_top,
                "daily_trend": daily_trend,
                "time_range": {
                    "latest": time_range["latest"].isoformat() if time_range["latest"] else None,
                    "earliest": time_range["earliest"].isoformat() if time_range["earliest"] else None,
                },
                "categories": categories,
            }
    except pymysql.err.OperationalError as e:
        raise HTTPException(status_code=503, detail=f"数据库不可用: {e}")
    except Exception as e:
        logging.exception("获取新闻统计失败")
        raise HTTPException(status_code=500, detail=f"获取新闻统计失败: {e}")
    finally:
        if conn and conn.open:
            conn.close()
