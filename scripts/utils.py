# Copyright (c) 2026 Jaysen. Licensed under the MIT License.
# Project: ecocal-db — Economic Calendar Database Skill
"""
ecocal-db 公用函数: DB连接、ecocal抓取、upsert、筛选/格式化
"""
import sqlite3
import os
import json
from datetime import datetime, timezone

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(SKILL_DIR, "data", "ecocal.db")

UPDATABLE_FIELDS = [
    "actual", "consensus", "previous", "revised",
    "is_better_than_expected", "ratio_deviation",
    "headline", "last_updated",
]

# ─── DB 连接 ───────────────────────────────────────────────

def get_conn(db_path=None):
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


# ─── ecocal 抓取 ────────────────────────────────────────────

def fetch_ecocal(start: str, end: str, retries: int = 2, retry_delay: int = 30):
    """
    start/end: "YYYY-MM-DD"
    返回 detailedCalendar DataFrame (41列)
    失败时自动重试，最多 retries 次，间隔 retry_delay 秒
    """
    import time
    from ecocal import Calendar
    last_err = None
    for attempt in range(retries + 1):
        try:
            ec = Calendar(
                startHorizon=start,
                endHorizon=end,
                withDetails=True,
                withProgressBar=False,
                nbThreads=10,
                preBuildCalendar=True,
            )
            return ec.detailedCalendar
        except Exception as e:
            last_err = e
            if attempt < retries:
                print(f"WARNING: fetch attempt {attempt + 1} failed: {e}. Retrying in {retry_delay}s...")
                time.sleep(retry_delay)
    raise last_err


# ─── upsert ─────────────────────────────────────────────────

def safe_float(val):
    try:
        return float(val) if val is not None and str(val).strip() not in ("", "nan", "None") else None
    except (ValueError, TypeError):
        return None


def safe_int(val):
    try:
        return int(val) if val is not None and str(val).strip() not in ("", "nan", "None") else None
    except (ValueError, TypeError):
        return None


def row_to_dict(row):
    """DataFrame row → 入库字段 dict"""
    def g(col):
        val = row.get(col)
        if val is None:
            return None
        import pandas as pd
        if pd.isna(val):
            return None
        return val

    category_raw = g("category")
    if category_raw is not None:
        try:
            category_str = json.dumps(category_raw) if not isinstance(category_raw, str) else category_raw
        except Exception:
            category_str = str(category_raw)
    else:
        category_str = None

    return {
        "id": g("Id"),
        "event_id": g("eventId"),
        "name": g("Name") or g("name"),
        "date_utc": g("dateUtc"),
        "currency": g("Currency") or g("currencyCode"),
        "country_code": g("countryCode"),
        "impact": g("Impact") or g("volatility"),
        "actual": safe_float(g("actual")),
        "consensus": safe_float(g("consensus")),
        "previous": safe_float(g("previous")),
        "revised": safe_float(g("revised")),
        "unit": g("unit"),
        "is_better_than_expected": safe_int(g("isBetterThanExpected")),
        "ratio_deviation": safe_float(g("ratioDeviation")),
        "period_date_utc": g("periodDateUtc"),
        "period_type": g("periodType"),
        "source": g("source"),
        "description": g("description"),
        "headline": g("headline"),
        "is_speech": safe_int(g("isSpeech")) or 0,
        "is_report": safe_int(g("isReport")) or 0,
        "is_preliminary": safe_int(g("isPreliminary")) or 0,
        "is_all_day": safe_int(g("isAllDay")) or 0,
        "category": category_str,
        "last_updated": safe_int(g("lastUpdated")),
    }


def upsert(conn, df, mode="update"):
    """
    mode="insert_only": 已存在则skip
    mode="update": 已存在且last_updated更大则UPDATE
    返回 {"inserted": N, "updated": N, "skipped": N}
    """
    stats = {"inserted": 0, "updated": 0, "skipped": 0}
    now_iso = datetime.now(timezone.utc).isoformat()

    for _, row in df.iterrows():
        d = row_to_dict(row)
        if not d["id"] or not d["name"] or not d["date_utc"] or not d["currency"]:
            stats["skipped"] += 1
            continue

        existing = conn.execute(
            "SELECT last_updated FROM economic_events WHERE id = ?", (d["id"],)
        ).fetchone()

        if existing is None:
            conn.execute("""
                INSERT INTO economic_events (
                    id, event_id, name, date_utc, currency, country_code, impact,
                    actual, consensus, previous, revised, unit,
                    is_better_than_expected, ratio_deviation,
                    period_date_utc, period_type, source, description, headline,
                    is_speech, is_report, is_preliminary, is_all_day, category,
                    last_updated, fetched_at, updated_at
                ) VALUES (
                    :id, :event_id, :name, :date_utc, :currency, :country_code, :impact,
                    :actual, :consensus, :previous, :revised, :unit,
                    :is_better_than_expected, :ratio_deviation,
                    :period_date_utc, :period_type, :source, :description, :headline,
                    :is_speech, :is_report, :is_preliminary, :is_all_day, :category,
                    :last_updated, :fetched_at, :updated_at
                )
            """, {**d, "fetched_at": now_iso, "updated_at": now_iso})
            stats["inserted"] += 1

        elif mode == "update" and (d["last_updated"] or 0) > (existing["last_updated"] or 0):
            conn.execute("""
                UPDATE economic_events SET
                    actual = :actual,
                    consensus = :consensus,
                    previous = :previous,
                    revised = :revised,
                    is_better_than_expected = :is_better_than_expected,
                    ratio_deviation = :ratio_deviation,
                    headline = :headline,
                    last_updated = :last_updated,
                    updated_at = :updated_at
                WHERE id = :id
            """, {**d, "updated_at": now_iso})
            stats["updated"] += 1

        else:
            stats["skipped"] += 1

    conn.commit()
    return stats


# ─── 通用筛选 ────────────────────────────────────────────────

def build_filter_clause(currencies=None, impacts=None, countries=None, name=None):
    """构建 WHERE 子句和参数列表"""
    clauses = []
    params = []

    if currencies:
        placeholders = ",".join("?" * len(currencies))
        clauses.append(f"currency IN ({placeholders})")
        params.extend(currencies)

    if impacts:
        placeholders = ",".join("?" * len(impacts))
        clauses.append(f"impact IN ({placeholders})")
        params.extend(impacts)

    if countries:
        placeholders = ",".join("?" * len(countries))
        clauses.append(f"country_code IN ({placeholders})")
        params.extend(countries)

    if name:
        clauses.append("name = ?")
        params.append(name)

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, params


# ─── 格式化输出 ──────────────────────────────────────────────

IMPACT_EMOJI = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "⚪", "NONE": "⚫"}


def format_event_table(rows, fmt="table"):
    """将 sqlite3.Row 列表格式化为表格/markdown/json/csv"""
    if not rows:
        return "No events found."

    if fmt == "json":
        return json.dumps([dict(r) for r in rows], ensure_ascii=False, indent=2)

    if fmt == "csv":
        import csv, io
        buf = io.StringIO()
        if rows:
            writer = csv.DictWriter(buf, fieldnames=dict(rows[0]).keys())
            writer.writeheader()
            writer.writerows([dict(r) for r in rows])
        return buf.getvalue()

    # table / markdown
    lines = []
    for r in rows:
        d = dict(r)
        impact = d.get("impact", "")
        emoji = IMPACT_EMOJI.get(impact, "  ")
        time_str = (d.get("date_utc") or "")[:16].replace("T", " ")
        actual_str = f"{d['actual']}" if d.get("actual") is not None else "-"
        consensus_str = f"{d['consensus']}" if d.get("consensus") is not None else "-"
        prev_str = f"{d['previous']}" if d.get("previous") is not None else "-"
        unit = d.get("unit") or ""
        lines.append(
            f"{emoji} {time_str} | {d.get('currency',''):<4} | {d.get('name','')[:45]:<45} | "
            f"A:{actual_str:>8} C:{consensus_str:>8} P:{prev_str:>8} {unit}"
        )
    return "\n".join(lines)
