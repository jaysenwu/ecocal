# Copyright (c) 2026 Jaysen. Licensed under the MIT License.
# Project: ecocal-db — Economic Calendar Database Skill
"""
分析报告: deviation-report / cross-country / indicator-summary / week-ahead
用法: python3 analyze.py <subcommand> [options]
"""
import argparse
import sys
import os
import json
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils import get_conn, DB_PATH


def parse_list(s, upper=True):
    if not s:
        return None
    parts = [x.strip() for x in s.split(",") if x.strip()]
    return [p.upper() for p in parts] if upper else parts


IMPACT_EMOJI = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "⚪", "NONE": "⚫"}

# ─── deviation-report ───────────────────────────────────────

def cmd_deviation_report(args, conn):
    from_date = args.from_date
    to_date = args.to_date
    impacts = parse_list(args.impact)

    query = """
        SELECT currency, name, date_utc, actual, consensus,
               (actual - consensus) AS surprise,
               ratio_deviation, is_better_than_expected, impact
        FROM economic_events
        WHERE actual IS NOT NULL AND consensus IS NOT NULL
    """
    params = []
    if from_date:
        query += " AND date_utc >= ?"
        params.append(f"{from_date}T00:00:00")
    if to_date:
        query += " AND date_utc <= ?"
        params.append(f"{to_date}T23:59:59")
    if impacts:
        query += " AND impact IN (" + ",".join("?" * len(impacts)) + ")"
        params.extend(impacts)
    query += " ORDER BY date_utc DESC"

    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("No data found for the specified criteria.")
        return

    impact_label = ",".join(impacts) if impacts else "ALL"
    date_label = f"{from_date or '?'} → {to_date or '?'}"
    print(f"## Deviation Report: {date_label} ({impact_label} Impact)\n")

    # Group by currency
    from collections import defaultdict
    by_cur = defaultdict(list)
    for r in rows:
        by_cur[r["currency"]].append(r)

    # Summary table
    print("### Summary")
    print("| Currency | Events | Beat | Miss | In-line | Avg Deviation |")
    print("|----------|--------|------|------|---------|---------------|")
    for cur in sorted(by_cur.keys()):
        evs = by_cur[cur]
        beat = sum(1 for e in evs if (e["is_better_than_expected"] or 0) == 1)
        miss = sum(1 for e in evs if (e["is_better_than_expected"] or 0) == 0 and e["surprise"] is not None and e["surprise"] < 0)
        inline = len(evs) - beat - miss
        deviations = [e["ratio_deviation"] for e in evs if e["ratio_deviation"] is not None]
        avg_dev = sum(deviations) / len(deviations) if deviations else 0
        print(f"| {cur:<8} | {len(evs):<6} | {beat:<4} | {miss:<4} | {inline:<7} | {avg_dev:+.2f}         |")

    # Notable surprises (top 5 by abs surprise)
    notable = sorted(
        [r for r in rows if r["surprise"] is not None],
        key=lambda r: abs(r["surprise"] or 0),
        reverse=True
    )[:5]

    if notable:
        print("\n### Notable Surprises")
        for r in notable:
            s = r["surprise"]
            emoji = "🟢" if (s or 0) > 0 else "🔴"
            ratio = f" ({r['ratio_deviation']:+.1%})" if r["ratio_deviation"] is not None else ""
            print(f"- {emoji} {r['name']} ({r['date_utc'][:10]}): "
                  f"Actual {r['actual']} vs Consensus {r['consensus']} ({s:+.2f}){ratio}")


# ─── cross-country ──────────────────────────────────────────

def cmd_cross_country(args, conn):
    name = args.name
    currencies = parse_list(args.currency)

    if not name:
        print("ERROR: --name is required for cross-country analysis")
        sys.exit(1)

    query = """
        SELECT currency, date_utc, actual, consensus, previous, is_better_than_expected
        FROM economic_events
        WHERE name = ? AND actual IS NOT NULL
    """
    params = [name]
    if currencies:
        query += " AND currency IN (" + ",".join("?" * len(currencies)) + ")"
        params.extend(currencies)
    query += " ORDER BY date_utc DESC"

    rows = conn.execute(query, params).fetchall()
    if not rows:
        print(f"No data found for: {name}")
        return

    # Latest per currency
    from collections import defaultdict
    by_cur = defaultdict(list)
    for r in rows:
        by_cur[r["currency"]].append(r)

    print(f"## Cross-Country: {name}\n")
    print("| Country | Latest | Previous | Trend | vs Consensus |")
    print("|---------|--------|----------|-------|--------------| ")

    for cur in sorted(by_cur.keys()):
        evs = sorted(by_cur[cur], key=lambda r: r["date_utc"], reverse=True)
        latest = evs[0]
        prev_val = evs[1]["actual"] if len(evs) > 1 else None

        actual = latest["actual"]
        consensus = latest["consensus"]
        prev = latest["previous"] or prev_val

        if prev is not None and actual is not None:
            trend = "↑" if actual > prev else ("↓" if actual < prev else "→")
        else:
            trend = "?"

        if consensus is not None and actual is not None:
            diff = actual - consensus
            if abs(diff) < 0.01:
                vs_con = "In-line"
            elif diff > 0:
                vs_con = f"Beat (+{diff:.2f})"
            else:
                vs_con = f"Miss ({diff:.2f})"
        else:
            vs_con = "N/A"

        print(f"| {cur:<7} | {actual:<6} | {prev if prev is not None else 'N/A':<8} | {trend:<5} | {vs_con:<12} |")

    print("\nObservations:")
    # Auto-generate simple observations
    data = [(cur, sorted(by_cur[cur], key=lambda r: r["date_utc"], reverse=True)[0]) for cur in by_cur]
    rising = [cur for cur, r in data
              if r["actual"] is not None and r["previous"] is not None and r["actual"] > r["previous"]]
    falling = [cur for cur, r in data
               if r["actual"] is not None and r["previous"] is not None and r["actual"] < r["previous"]]
    if rising:
        print(f"- 上行: {', '.join(rising)}")
    if falling:
        print(f"- 下行: {', '.join(falling)}")


# ─── indicator-summary ──────────────────────────────────────

def cmd_indicator_summary(args, conn):
    name = args.name
    currency = args.currency.upper() if args.currency else None
    periods = args.periods or 12

    if not name:
        print("ERROR: --name is required for indicator-summary")
        sys.exit(1)

    query = "SELECT * FROM economic_events WHERE name = ?"
    params = [name]
    if currency:
        query += " AND currency = ?"
        params.append(currency)
    query += " ORDER BY date_utc DESC LIMIT ?"
    params.append(periods)

    rows = conn.execute(query, params).fetchall()
    if not rows:
        print(f"No data found for: {name}")
        return

    rows_asc = list(reversed(rows))
    latest = rows[0]
    has_actual = [r for r in rows_asc if r["actual"] is not None]

    title = name
    if currency:
        title += f" ({currency})"
    print(f"## Indicator Summary: {title}\n")

    # Latest
    print("### Latest")
    date_str = (latest["date_utc"] or "")[:10]
    print(f"- Date: {date_str}")
    actual_str = str(latest["actual"]) if latest["actual"] is not None else "TBD"
    con_str = str(latest["consensus"]) if latest["consensus"] is not None else "N/A"
    prev_str = str(latest["previous"]) if latest["previous"] is not None else "N/A"
    unit = latest["unit"] or ""
    print(f"- Actual: {actual_str}{unit} | Consensus: {con_str}{unit} | Previous: {prev_str}{unit}")

    if latest["actual"] is not None and latest["consensus"] is not None:
        diff = latest["actual"] - latest["consensus"]
        verdict = f"{'✅ Beat' if diff > 0 else ('❌ Miss' if diff < 0 else '➡️ In-line')} consensus by {diff:+.2f}"
        print(f"- Verdict: {verdict}")

    # Historical stats
    if has_actual:
        actuals = [r["actual"] for r in has_actual]
        import statistics
        avg = statistics.mean(actuals)
        mn = min(actuals)
        mx = max(actuals)
        recent3 = " → ".join(str(r["actual"]) for r in has_actual[-3:])

        print(f"\n### Historical (last {len(has_actual)} periods with data)")
        print(f"- Range: {mn} — {mx}")
        print(f"- Average: {avg:.2f}")
        print(f"- Last 3: {recent3}")

        beat = sum(1 for r in has_actual
                   if r["actual"] is not None and r["consensus"] is not None and r["actual"] > r["consensus"])
        miss = sum(1 for r in has_actual
                   if r["actual"] is not None and r["consensus"] is not None and r["actual"] < r["consensus"])
        inline = sum(1 for r in has_actual
                     if r["actual"] is not None and r["consensus"] is not None and r["actual"] == r["consensus"])
        print(f"- Consensus accuracy: Beat {beat}x, Miss {miss}x, In-line {inline}x")

    # Next release
    future = conn.execute(
        "SELECT date_utc FROM economic_events WHERE name = ? AND date_utc > ? ORDER BY date_utc LIMIT 1",
        (name, latest["date_utc"])
    ).fetchone()
    if future:
        print(f"\n### Next Release\n- {future['date_utc']}")


# ─── week-ahead ─────────────────────────────────────────────

def cmd_week_ahead(args, conn):
    now = datetime.now(timezone.utc)
    # Next Monday
    days_ahead = 7 - now.weekday()
    if days_ahead == 7:
        days_ahead = 0
    next_mon = now + timedelta(days=days_ahead)
    next_sun = next_mon + timedelta(days=6)
    start = next_mon.strftime("%Y-%m-%d")
    end   = next_sun.strftime("%Y-%m-%d")

    query = """
        SELECT date_utc, name, currency, impact, consensus, previous, unit
        FROM economic_events
        WHERE date_utc BETWEEN ? AND ?
    """
    params = [f"{start}T00:00:00", f"{end}T23:59:59"]
    currencies = parse_list(args.currency)
    if currencies:
        query += " AND currency IN (" + ",".join("?" * len(currencies)) + ")"
        params.extend(currencies)
    query += " ORDER BY date_utc"

    rows = conn.execute(query, params).fetchall()

    print(f"## Week Ahead: {start} → {end}\n")

    # HIGH impact section
    high_rows = [r for r in rows if r["impact"] == "HIGH"]
    if high_rows:
        print("### 🔴 Critical Events (HIGH Impact)\n")
        cur_day = None
        for r in high_rows:
            day = r["date_utc"][:10]
            if day != cur_day:
                d = datetime.strptime(day, "%Y-%m-%d")
                print(f"**{d.strftime('%a %m/%d')}**")
                cur_day = day
            time_str = r["date_utc"][11:16]
            con_str = f"Consensus: {r['consensus']}{r['unit'] or ''}" if r["consensus"] is not None else ""
            prev_str = f"Prev: {r['previous']}{r['unit'] or ''}" if r["previous"] is not None else ""
            extras = " | ".join(x for x in [con_str, prev_str] if x)
            print(f"- {time_str} UTC | {r['currency']} {r['name']}" + (f" | {extras}" if extras else ""))
        print()

    # Data density
    print("### 📊 Data Density")
    print("| Day | HIGH | MEDIUM | Total |")
    print("|-----|------|--------|-------|")

    from collections import defaultdict
    by_day = defaultdict(lambda: {"HIGH": 0, "MEDIUM": 0, "total": 0})
    for r in rows:
        day = r["date_utc"][:10]
        impact = r["impact"] or "NONE"
        by_day[day]["total"] += 1
        if impact in ("HIGH", "MEDIUM"):
            by_day[day][impact] += 1

    cur = datetime.strptime(start, "%Y-%m-%d")
    for _ in range(7):
        d = cur.strftime("%Y-%m-%d")
        info = by_day.get(d, {"HIGH": 0, "MEDIUM": 0, "total": 0})
        dow = cur.strftime("%a")
        print(f"| {dow} | {info['HIGH']:<4} | {info['MEDIUM']:<6} | {info['total']:<5} |")
        cur += timedelta(days=1)

    print(f"\nTotal: {len(rows)} events (HIGH: {len(high_rows)}, MEDIUM: {sum(1 for r in rows if r['impact'] == 'MEDIUM')})")


def main():
    parser = argparse.ArgumentParser(description="ecocal analysis reports")
    parser.add_argument("subcommand", choices=["deviation-report", "cross-country", "indicator-summary", "week-ahead"])
    parser.add_argument("--db", default=None)
    parser.add_argument("--name", default=None)
    parser.add_argument("--currency", default=None)
    parser.add_argument("--impact", default=None)
    parser.add_argument("--country", default=None)
    parser.add_argument("--periods", type=int, default=12)
    parser.add_argument("--from", dest="from_date", default=None)
    parser.add_argument("--to", dest="to_date", default=None)
    parser.add_argument("--format", default="markdown", choices=["markdown", "json"])
    parser.add_argument("--with-chart", action="store_true")
    args = parser.parse_args()

    conn = get_conn(args.db)
    dispatch = {
        "deviation-report":   cmd_deviation_report,
        "cross-country":      cmd_cross_country,
        "indicator-summary":  cmd_indicator_summary,
        "week-ahead":         cmd_week_ahead,
    }
    dispatch[args.subcommand](args, conn)
    conn.close()


if __name__ == "__main__":
    main()
