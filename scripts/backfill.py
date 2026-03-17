# Copyright (c) 2026 Jaysen. Licensed under the MIT License.
# Project: ecocal-db — Economic Calendar Database Skill
"""
历史数据回填：按月份批量导入历史数据
用法：python3 backfill.py --start 2025-01-01 --end 2026-02-14 [--db /path/to/ecocal.db]
"""
import argparse
import sys
import os
import time
import traceback
from datetime import datetime, timedelta, timezone
from dateutil.relativedelta import relativedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils import get_conn, DB_PATH, fetch_ecocal, upsert


def backfill_month(db_path, year, month):
    """回填单个月份的数据"""
    start_date = f"{year}-{month:02d}-01"
    # 计算月末
    if month == 12:
        next_year = year + 1
        next_month = 1
    else:
        next_year = year
        next_month = month + 1
    end_date = f"{next_year}-{next_month:02d}-01"
    # 减一天得到月末
    end_dt = datetime.strptime(end_date, "%Y-%m-%d") - timedelta(days=1)
    end_date = end_dt.strftime("%Y-%m-%d")

    print(f"  Fetching {start_date} → {end_date}...", end=" ", flush=True)

    try:
        df = fetch_ecocal(start_date, end_date)
        if len(df) == 0:
            print("No data")
            return 0

        conn = get_conn(db_path)
        stats = upsert(conn, df, mode="insert_only")
        conn.close()

        print(f"{len(df)} events, inserted={stats['inserted']}, skipped={stats['skipped']}")
        return stats['inserted']
    except Exception as e:
        print(f"ERROR: {e}")
        traceback.print_exc()
        return 0


def backfill_range(db_path=None, start_date=None, end_date=None):
    """按月份批量回填指定日期范围的数据"""
    path = db_path or DB_PATH

    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")

    print(f"Backfill range: {start_date} → {end_date}")
    print(f"Database: {path}")
    print()

    total_inserted = 0
    total_events = 0
    start_time = time.time()

    current = start
    while current <= end:
        year = current.year
        month = current.month

        # 计算这个月实际应该结束的日期
        if current == start:
            # 第一个月，从 start_date 开始
            month_start = start
        else:
            month_start = datetime(year, month, 1)

        if current == end:
            # 最后一个月，到 end_date 结束
            month_end = end
        else:
            # 月末
            if month == 12:
                month_end = datetime(year, 12, 31)
            else:
                month_end = datetime(year, month + 1, 1) - timedelta(days=1)

        start_str = month_start.strftime("%Y-%m-%d")
        end_str = month_end.strftime("%Y-%m-%d")

        print(f"[{year}-{month:02d}] {start_str} → {end_str}", end=": ")

        try:
            df = fetch_ecocal(start_str, end_str)
            if len(df) > 0:
                conn = get_conn(path)
                stats = upsert(conn, df, mode="insert_only")
                conn.close()

                total_inserted += stats['inserted']
                total_events += len(df)
                print(f"{len(df)} events, inserted={stats['inserted']}, skipped={stats['skipped']}")
            else:
                print("No data")
        except Exception as e:
            print(f"ERROR: {e}")
            traceback.print_exc()

        # 移到下个月
        current = current + relativedelta(months=1)

    elapsed = time.time() - start_time
    print()
    print(f"Backfill completed in {elapsed:.1f}s | Total events: {total_events:,} | Inserted: {total_inserted:,}")
    return {"total_events": total_events, "inserted": total_inserted, "elapsed": elapsed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Backfill historical economic calendar data")
    parser.add_argument("--start", required=True, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", required=True, help="End date (YYYY-MM-DD)")
    parser.add_argument("--db", default=None, help="Path to SQLite database")
    args = parser.parse_args()

    backfill_range(
        db_path=args.db,
        start_date=args.start,
        end_date=args.end
    )
