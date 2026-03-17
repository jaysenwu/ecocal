# Copyright (c) 2026 Jaysen. Licensed under the MIT License.
# Project: ecocal-db — Economic Calendar Database Skill
"""
查询命令: today / week / range / updated / stats / help
用法: python3 query.py <subcommand> [options]
"""
import argparse
import sys
import os
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils import get_conn, DB_PATH, build_filter_clause, format_event_table


def parse_list(s):
    return [x.strip().upper() for x in s.split(",") if x.strip()] if s else None


def cmd_today(args, conn):
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y-%m-%d")
    where_extra, params = build_filter_clause(
        currencies=parse_list(args.currency),
        impacts=parse_list(args.impact),
        countries=parse_list(args.country),
    )
    base = f"date_utc >= '{date_str}T00:00:00' AND date_utc <= '{date_str}T23:59:59'"
    where = f"WHERE {base}" + (f" AND {where_extra[6:]}" if where_extra else "")
    rows = conn.execute(
        f"SELECT * FROM economic_events {where} ORDER BY date_utc", params
    ).fetchall()
    print(f"=== Today ({date_str}) — {len(rows)} events ===")
    print(format_event_table(rows, args.format))


def cmd_week(args, conn):
    now = datetime.now(timezone.utc)
    mon = now - timedelta(days=now.weekday())
    sun = mon + timedelta(days=6)
    start = mon.strftime("%Y-%m-%d")
    end = sun.strftime("%Y-%m-%d")
    where_extra, params = build_filter_clause(
        currencies=parse_list(args.currency),
        impacts=parse_list(args.impact),
        countries=parse_list(args.country),
    )
    base = f"date_utc >= '{start}T00:00:00' AND date_utc <= '{end}T23:59:59'"
    where = f"WHERE {base}" + (f" AND {where_extra[6:]}" if where_extra else "")
    rows = conn.execute(
        f"SELECT * FROM economic_events {where} ORDER BY date_utc", params
    ).fetchall()
    print(f"=== This Week ({start} → {end}) — {len(rows)} events ===")
    print(format_event_table(rows, args.format))


def cmd_range(args, conn):
    where_extra, params = build_filter_clause(
        currencies=parse_list(args.currency),
        impacts=parse_list(args.impact),
        countries=parse_list(args.country),
    )
    base = f"date_utc >= '{args.from_date}T00:00:00' AND date_utc <= '{args.to_date}T23:59:59'"
    where = f"WHERE {base}" + (f" AND {where_extra[6:]}" if where_extra else "")
    rows = conn.execute(
        f"SELECT * FROM economic_events {where} ORDER BY date_utc", params
    ).fetchall()
    print(f"=== Range ({args.from_date} → {args.to_date}) — {len(rows)} events ===")
    print(format_event_table(rows, args.format))


def cmd_updated(args, conn):
    since_hours = args.since if args.since else 1
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=since_hours)).isoformat()
    rows = conn.execute(
        "SELECT * FROM economic_events WHERE updated_at >= ? ORDER BY updated_at DESC",
        (cutoff,)
    ).fetchall()
    print(f"=== Updated in last {since_hours}h — {len(rows)} events ===")
    print(format_event_table(rows, args.format))


def cmd_stats(args, conn):
    total = conn.execute("SELECT COUNT(*) FROM economic_events").fetchone()[0]
    if total == 0:
        print("Database is empty. Run: ecocal sync")
        return

    date_range = conn.execute(
        "SELECT MIN(date_utc), MAX(date_utc) FROM economic_events"
    ).fetchone()
    last_sync = conn.execute(
        "SELECT MAX(fetched_at) FROM economic_events"
    ).fetchone()[0]

    db_size = os.path.getsize(DB_PATH) / (1024 * 1024)

    print(f"Database: {DB_PATH} ({db_size:.1f} MB)")
    print(f"Total events: {total:,}")
    print(f"Date range: {(date_range[0] or '')[:10]} → {(date_range[1] or '')[:10]}")

    # by impact
    impact_rows = conn.execute(
        "SELECT impact, COUNT(*) FROM economic_events GROUP BY impact ORDER BY COUNT(*) DESC"
    ).fetchall()
    impact_str = ", ".join(f"{r[0] or 'NULL'}={r[1]}" for r in impact_rows)
    print(f"By impact: {impact_str}")

    # by currency (top 10)
    cur_rows = conn.execute(
        "SELECT currency, COUNT(*) FROM economic_events GROUP BY currency ORDER BY COUNT(*) DESC LIMIT 10"
    ).fetchall()
    cur_str = ", ".join(f"{r[0]}={r[1]}" for r in cur_rows)
    print(f"By currency (top 10): {cur_str}")

    print(f"Last sync: {(last_sync or 'never')[:19]}Z")


def cmd_help(args, conn):
    print("""
ecocal — Economic Calendar Database

Commands:
  sync                        Sync data (backfill + rolling update)
  today                       Show today's events
  week                        Show this week's events
  range <from> <to>           Show events in date range
  updated                     Show recently updated events
  stats                       Database statistics
  chart trend                 Historical trend chart
  chart surprise              Actual vs Consensus chart
  chart compare               Cross-country/cross-indicator chart
  chart heatmap               Event density heatmap
  chart deviation             Deviation distribution chart
  analyze deviation-report    Surprise statistics report
  analyze cross-country       Cross-country indicator comparison
  analyze indicator-summary   Single indicator deep analysis
  analyze week-ahead          Next week preview

Common options:
  --currency USD,CNY,EUR      Filter by currency
  --impact HIGH,MEDIUM        Filter by impact level
  --country US,CN,JP          Filter by country code
  --format table|json|csv     Output format (default: table)
  --periods N                 Last N periods (charts/analysis)
  --from YYYY-MM-DD           Date range start
  --to YYYY-MM-DD             Date range end
""")


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("subcommand", choices=["today", "week", "range", "updated", "stats", "help"])
    parser.add_argument("--db", default=None)
    parser.add_argument("--currency", default=None)
    parser.add_argument("--impact", default=None)
    parser.add_argument("--country", default=None)
    parser.add_argument("--format", default="table", choices=["table", "json", "csv", "markdown"])
    parser.add_argument("--since", type=int, default=1, help="Hours for updated command")
    parser.add_argument("from_date", nargs="?", default=None)
    parser.add_argument("to_date", nargs="?", default=None)
    args = parser.parse_args()

    conn = get_conn(args.db)
    dispatch = {
        "today": cmd_today,
        "week": cmd_week,
        "range": cmd_range,
        "updated": cmd_updated,
        "stats": cmd_stats,
        "help": cmd_help,
    }
    dispatch[args.subcommand](args, conn)
    conn.close()


if __name__ == "__main__":
    main()
