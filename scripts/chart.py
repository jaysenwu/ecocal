# Copyright (c) 2026 Jaysen. Licensed under the MIT License.
# Project: ecocal-db — Economic Calendar Database Skill
"""
图表生成: trend / surprise / compare / heatmap / deviation
用法: python3 chart.py <subcommand> [options]
"""
import argparse
import sys
import os
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils import get_conn, DB_PATH

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(SKILL_DIR, "output")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as mticker
from matplotlib.patches import Patch

plt.rcParams["font.sans-serif"] = ["PingFang SC", "Heiti SC", "Arial Unicode MS", "Arial"]
plt.rcParams["axes.unicode_minus"] = False

COLORS = {
    "actual":    "#2563EB",
    "consensus": "#F59E0B",
    "previous":  "#9CA3AF",
    "positive":  "#10B981",
    "negative":  "#EF4444",
    "high":      "#EF4444",
    "medium":    "#F59E0B",
}
FIG_SIZE = (12, 6)
DPI = 150


def slugify(s):
    import re
    return re.sub(r"[^a-zA-Z0-9]+", "_", s)[:40].strip("_").lower()


def save_fig(fig, filename):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, filename)
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"Chart saved: {path}")
    return path


# ─── trend ──────────────────────────────────────────────────

def cmd_trend(args, conn):
    name = args.name
    currency = args.currency.upper() if args.currency else None
    periods = args.periods or 12

    if not name:
        print("ERROR: --name is required for trend chart")
        sys.exit(1)

    query = "SELECT date_utc, actual, consensus, previous, unit FROM economic_events WHERE name = ?"
    params = [name]
    if currency:
        query += " AND currency = ?"
        params.append(currency)
    if args.from_date and args.to_date:
        query += f" AND date_utc BETWEEN '{args.from_date}T00:00:00' AND '{args.to_date}T23:59:59'"
        query += " AND actual IS NOT NULL ORDER BY date_utc"
    else:
        query += " AND actual IS NOT NULL ORDER BY date_utc DESC LIMIT ?"
        params.append(periods)

    rows = conn.execute(query, params).fetchall()
    if len(rows) < 2:
        print("Insufficient data for chart (need ≥ 2 data points)")
        return

    # Sort ascending for display
    rows = sorted(rows, key=lambda r: r["date_utc"])
    dates = [r["date_utc"][:10] for r in rows]
    actuals   = [r["actual"] for r in rows]
    consensus = [r["consensus"] for r in rows]
    previous  = [r["previous"] for r in rows]
    unit = rows[-1]["unit"] or ""

    fig, ax = plt.subplots(figsize=FIG_SIZE)
    ax.plot(dates, actuals,   "o-", color=COLORS["actual"],    label="Actual",    linewidth=2, markersize=5)
    ax.plot(dates, consensus, "--", color=COLORS["consensus"], label="Consensus", linewidth=1.5)
    ax.plot(dates, previous,  "-",  color=COLORS["previous"],  label="Previous",  linewidth=1, alpha=0.6)

    title = f"{name}"
    if currency:
        title += f" ({currency})"
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel(f"Value ({unit})" if unit else "Value")
    ax.legend()
    ax.grid(True, alpha=0.3)

    # Rotate x labels
    plt.xticks(rotation=45, ha="right", fontsize=8)
    ax.xaxis.set_major_locator(mticker.MaxNLocator(12))

    # Annotate latest
    latest_actual = actuals[-1]
    if latest_actual is not None:
        ax.annotate(f"{latest_actual}{unit}", xy=(dates[-1], latest_actual),
                    xytext=(5, 5), textcoords="offset points", fontsize=9, color=COLORS["actual"])

    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    cur_slug = f"_{currency}" if currency else ""
    filename = f"trend{cur_slug}_{slugify(name)}_{today}.png"
    save_fig(fig, filename)


# ─── surprise ───────────────────────────────────────────────

def cmd_surprise(args, conn):
    currency = args.currency.upper() if args.currency else None
    periods = args.periods or 12

    query = """
        SELECT name, date_utc, actual, consensus,
               (actual - consensus) AS surprise,
               ratio_deviation, is_better_than_expected
        FROM economic_events
        WHERE actual IS NOT NULL AND consensus IS NOT NULL
    """
    params = []
    if args.name:
        query += " AND name = ?"
        params.append(args.name)
    if currency:
        query += " AND currency = ?"
        params.append(currency)
    if args.impact:
        impacts = [x.strip().upper() for x in args.impact.split(",")]
        query += " AND impact IN (" + ",".join("?" * len(impacts)) + ")"
        params.extend(impacts)
    query += " ORDER BY date_utc DESC LIMIT ?"
    params.append(periods)

    rows = conn.execute(query, params).fetchall()
    if len(rows) < 1:
        print("Insufficient data for chart")
        return

    rows = sorted(rows, key=lambda r: r["date_utc"])
    labels = [f"{r['date_utc'][:10]}\n{r['name'][:20]}" for r in rows]
    surprises = [r["surprise"] for r in rows]
    colors = [COLORS["positive"] if (s or 0) >= 0 else COLORS["negative"] for s in surprises]

    fig, ax = plt.subplots(figsize=FIG_SIZE)
    bars = ax.bar(range(len(labels)), surprises, color=colors)
    ax.axhline(0, color="black", linewidth=0.8, linestyle="--")

    for bar, val in zip(bars, surprises):
        if val is not None:
            ax.text(bar.get_x() + bar.get_width() / 2, val,
                    f"{val:+.2f}", ha="center",
                    va="bottom" if val >= 0 else "top", fontsize=7)

    title = f"Surprise (Actual - Consensus)"
    if args.name:
        title = f"{args.name} — {title}"
    if currency:
        title += f" [{currency}]"
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=7)
    legend_elements = [Patch(facecolor=COLORS["positive"], label="Beat"),
                       Patch(facecolor=COLORS["negative"], label="Miss")]
    ax.legend(handles=legend_elements)
    ax.grid(True, axis="y", alpha=0.3)

    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    cur_slug = f"_{currency}" if currency else ""
    name_slug = f"_{slugify(args.name)}" if args.name else ""
    filename = f"surprise{cur_slug}{name_slug}_{today}.png"
    save_fig(fig, filename)


# ─── compare ────────────────────────────────────────────────

def cmd_compare(args, conn):
    periods = args.periods or 12
    names = [n.strip() for n in args.name.split(",")] if args.name else []
    currencies = [c.strip().upper() for c in args.currency.split(",")] if args.currency else []

    query = """
        SELECT name, currency, date_utc, actual, unit
        FROM economic_events
        WHERE actual IS NOT NULL
    """
    params = []
    conditions = []

    if names and currencies:
        # name × currency combos
        name_ph = ",".join("?" * len(names))
        cur_ph = ",".join("?" * len(currencies))
        conditions.append(f"(name IN ({name_ph}) AND currency IN ({cur_ph}))")
        params.extend(names + currencies)
    elif names:
        name_ph = ",".join("?" * len(names))
        conditions.append(f"name IN ({name_ph})")
        params.extend(names)
    elif currencies:
        cur_ph = ",".join("?" * len(currencies))
        conditions.append(f"currency IN ({cur_ph})")
        params.extend(currencies)

    if conditions:
        query += " AND " + " AND ".join(conditions)
    query += " ORDER BY date_utc DESC"

    rows = conn.execute(query, params).fetchall()
    if not rows:
        print("No data found for comparison")
        return

    # Group by (name, currency)
    from collections import defaultdict
    groups = defaultdict(list)
    for r in rows:
        key = f"{r['currency']} {r['name'][:25]}"
        groups[key].append((r["date_utc"][:10], r["actual"]))

    # Limit periods per group
    for k in groups:
        groups[k] = sorted(groups[k], key=lambda x: x[0])[-periods:]

    fig, ax = plt.subplots(figsize=FIG_SIZE)
    cmap = plt.get_cmap("tab10")
    for i, (label, data) in enumerate(groups.items()):
        dates, vals = zip(*data)
        ax.plot(dates, vals, "o-", label=label, color=cmap(i % 10), linewidth=2, markersize=4)

    title = "Comparison"
    if names:
        title = names[0][:40] + (" & ..." if len(names) > 1 else "")
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel("Value")
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)
    plt.xticks(rotation=45, ha="right", fontsize=8)
    ax.xaxis.set_major_locator(mticker.MaxNLocator(12))

    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    type_slug = slugify(names[0] if names else (currencies[0] if currencies else "compare"))
    filename = f"compare_{type_slug}_{today}.png"
    save_fig(fig, filename)


# ─── heatmap ────────────────────────────────────────────────

def cmd_heatmap(args, conn):
    from_date = args.from_date
    to_date = args.to_date
    if not from_date or not to_date:
        now = datetime.now(timezone.utc)
        from_date = now.strftime("%Y-%m-01")
        import calendar
        last_day = calendar.monthrange(now.year, now.month)[1]
        to_date = now.strftime(f"%Y-%m-{last_day:02d}")

    query = """
        SELECT DATE(date_utc) AS event_date,
               COUNT(*) AS total,
               SUM(CASE WHEN impact = 'HIGH' THEN 1 ELSE 0 END) AS high_cnt,
               SUM(CASE WHEN impact = 'MEDIUM' THEN 1 ELSE 0 END) AS medium_cnt
        FROM economic_events
        WHERE date_utc BETWEEN ? AND ?
    """
    params = [f"{from_date}T00:00:00", f"{to_date}T23:59:59"]
    if args.currency:
        currencies = [c.strip().upper() for c in args.currency.split(",")]
        query += " AND currency IN (" + ",".join("?" * len(currencies)) + ")"
        params.extend(currencies)
    query += " GROUP BY event_date ORDER BY event_date"

    rows = conn.execute(query, params).fetchall()
    data = {r["event_date"]: {"total": r["total"], "high": r["high_cnt"], "medium": r["medium_cnt"]}
            for r in rows}

    # Build calendar grid
    from datetime import date, timedelta as td
    start = date.fromisoformat(from_date)
    end   = date.fromisoformat(to_date)

    # Pad to week boundary
    days = []
    cur = start - td(days=start.weekday())
    while cur <= end + td(days=(6 - end.weekday())):
        days.append(cur)
        cur += td(days=1)

    weeks = [days[i:i+7] for i in range(0, len(days), 7)]
    fig, ax = plt.subplots(figsize=(max(12, len(weeks) * 1.5), 4))

    weekday_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week):
            d_str = day.isoformat()
            info = data.get(d_str, {"total": 0, "high": 0, "medium": 0})
            high = info["high"]
            # Color by high count
            if day < start or day > end:
                color = "#F8F8F8"
                alpha = 0.3
            elif high == 0:
                color = "#FFFFFF"
                alpha = 1
            elif high <= 2:
                color = "#FEF9C3"
                alpha = 1
            elif high <= 4:
                color = "#FED7AA"
                alpha = 1
            else:
                color = "#FCA5A5"
                alpha = 1

            rect = plt.Rectangle((wi, 6 - di), 1, 1, facecolor=color,
                                  edgecolor="#CCCCCC", linewidth=0.5)
            ax.add_patch(rect)

            if start <= day <= end:
                ax.text(wi + 0.5, 6 - di + 0.7, str(day.day), ha="center", va="center",
                        fontsize=8, color="#374151")
                if high > 0:
                    ax.text(wi + 0.5, 6 - di + 0.25, f"H:{high}", ha="center", va="center",
                            fontsize=6, color=COLORS["high"])

    ax.set_xlim(0, len(weeks))
    ax.set_ylim(0, 7)
    ax.set_yticks([i + 0.5 for i in range(7)])
    ax.set_yticklabels(reversed(weekday_labels), fontsize=8)
    ax.set_xticks([])
    ax.set_title(f"Event Density Heatmap ({from_date} → {to_date})", fontsize=12, fontweight="bold")

    # Legend
    legend_elements = [
        Patch(facecolor="#FFFFFF", edgecolor="#CCC", label="0 HIGH"),
        Patch(facecolor="#FEF9C3", label="1-2 HIGH"),
        Patch(facecolor="#FED7AA", label="3-4 HIGH"),
        Patch(facecolor="#FCA5A5", label="5+ HIGH"),
    ]
    ax.legend(handles=legend_elements, loc="upper right", fontsize=7)

    filename = f"heatmap_{from_date}_{to_date}.png"
    save_fig(fig, filename)


# ─── deviation ──────────────────────────────────────────────

def cmd_deviation(args, conn):
    currency = args.currency.upper() if args.currency else None
    periods = args.periods or 50

    query = """
        SELECT ratio_deviation FROM economic_events
        WHERE ratio_deviation IS NOT NULL AND actual IS NOT NULL
    """
    params = []
    if currency:
        query += " AND currency = ?"
        params.append(currency)
    if args.impact:
        impacts = [x.strip().upper() for x in args.impact.split(",")]
        query += " AND impact IN (" + ",".join("?" * len(impacts)) + ")"
        params.extend(impacts)
    query += " ORDER BY date_utc DESC LIMIT ?"
    params.append(periods)

    rows = conn.execute(query, params).fetchall()
    if len(rows) < 5:
        print("Insufficient data for deviation chart (need ≥ 5 data points)")
        return

    vals = [r["ratio_deviation"] for r in rows]
    import numpy as np
    arr = np.array(vals)

    fig, ax = plt.subplots(figsize=FIG_SIZE)
    ax.hist(arr, bins=20, color=COLORS["actual"], alpha=0.7, edgecolor="white")

    # KDE
    try:
        from scipy.stats import gaussian_kde
        kde = gaussian_kde(arr)
        xs = np.linspace(arr.min(), arr.max(), 200)
        ax2 = ax.twinx()
        ax2.plot(xs, kde(xs), color=COLORS["consensus"], linewidth=2, label="KDE")
        ax2.set_ylabel("Density")
        ax2.legend(loc="upper right")
    except ImportError:
        pass

    mean_val = float(np.mean(arr))
    median_val = float(np.median(arr))
    std_val = float(np.std(arr))
    ax.axvline(mean_val,   color="red",    linestyle="--", label=f"Mean={mean_val:.3f}")
    ax.axvline(median_val, color="orange", linestyle=":", label=f"Median={median_val:.3f}")

    title = "Ratio Deviation Distribution"
    if currency:
        title += f" ({currency})"
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xlabel("Ratio Deviation")
    ax.set_ylabel("Count")
    ax.legend(fontsize=8)

    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    cur_slug = f"_{currency}" if currency else ""
    filename = f"deviation{cur_slug}_{today}.png"
    save_fig(fig, filename)


def main():
    parser = argparse.ArgumentParser(description="ecocal chart generator")
    parser.add_argument("subcommand", choices=["trend", "surprise", "compare", "heatmap", "deviation"])
    parser.add_argument("--db", default=None)
    parser.add_argument("--name", default=None, help="Event name (exact or comma-separated)")
    parser.add_argument("--currency", default=None, help="Currency code(s), comma-separated")
    parser.add_argument("--impact", default=None, help="Impact level(s), comma-separated")
    parser.add_argument("--country", default=None)
    parser.add_argument("--periods", type=int, default=None, help="Last N periods")
    parser.add_argument("--from", dest="from_date", default=None)
    parser.add_argument("--to", dest="to_date", default=None)
    parser.add_argument("--output", default=None, help="Output directory")
    parser.add_argument("--lang", default="en", choices=["en", "zh"])
    args = parser.parse_args()

    global OUTPUT_DIR
    if args.output:
        OUTPUT_DIR = args.output

    conn = get_conn(args.db)
    dispatch = {
        "trend": cmd_trend,
        "surprise": cmd_surprise,
        "compare": cmd_compare,
        "heatmap": cmd_heatmap,
        "deviation": cmd_deviation,
    }
    dispatch[args.subcommand](args, conn)
    conn.close()


if __name__ == "__main__":
    main()
