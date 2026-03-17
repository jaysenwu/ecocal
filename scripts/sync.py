# Copyright (c) 2026 Jaysen. Licensed under the MIT License.
# Project: ecocal-db — Economic Calendar Database Skill
"""
两阶段数据同步: 回填 + 滚动更新
用法: python3 sync.py [--db /path/to/ecocal.db]
"""
import argparse
import sys
import os
import time
import traceback
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils import get_conn, DB_PATH, fetch_ecocal, upsert
from setup_db import setup


def sync(db_path=None):
    path = db_path or DB_PATH
    # 确保数据库已初始化
    setup(path)

    conn = get_conn(path)
    now = datetime.now(timezone.utc)
    start_time = time.time()

    print(f"[{now.isoformat()[:19]}Z] Sync started")

    # Rolling Update (today-7d → today+14d)
    ro_start = (now - timedelta(days=7)).strftime("%Y-%m-%d")
    ro_end   = (now + timedelta(days=14)).strftime("%Y-%m-%d")
    print(f"Rolling {ro_start} → {ro_end}: fetching...", end=" ", flush=True)
    try:
        df_ro = fetch_ecocal(ro_start, ro_end)
        stats_ro = upsert(conn, df_ro, mode="update")
        print(f"{len(df_ro)} events, inserted={stats_ro['inserted']}, updated={stats_ro['updated']}, skipped={stats_ro['skipped']}")
    except Exception as e:
        print(f"ERROR: {e}")
        traceback.print_exc()
        stats_ro = {"inserted": 0, "updated": 0, "skipped": 0}

    conn.close()
    elapsed = time.time() - start_time
    print(f"Sync completed in {elapsed:.1f}s | New: {stats_ro['inserted']}, Updated: {stats_ro['updated']}")
    return {"rolling": stats_ro, "elapsed": elapsed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sync economic calendar data")
    parser.add_argument("--db", default=None, help="Path to SQLite database")
    args = parser.parse_args()
    sync(args.db)
