# Copyright (c) 2026 Jaysen. Licensed under the MIT License.
# Project: ecocal-db — Economic Calendar Database Skill
"""
初始化数据库: 建表 + 索引
用法: python3 setup_db.py [--db /path/to/ecocal.db]
"""
import argparse
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from utils import get_conn, DB_PATH

DDL = """
CREATE TABLE IF NOT EXISTS economic_events (
    id                      TEXT PRIMARY KEY,
    event_id                TEXT,
    name                    TEXT NOT NULL,
    date_utc                TEXT NOT NULL,
    currency                TEXT NOT NULL,
    country_code            TEXT,
    impact                  TEXT,
    actual                  REAL,
    consensus               REAL,
    previous                REAL,
    revised                 REAL,
    unit                    TEXT,
    is_better_than_expected  INTEGER,
    ratio_deviation         REAL,
    period_date_utc         TEXT,
    period_type             TEXT,
    source                  TEXT,
    description             TEXT,
    headline                TEXT,
    is_speech               INTEGER DEFAULT 0,
    is_report               INTEGER DEFAULT 0,
    is_preliminary          INTEGER DEFAULT 0,
    is_all_day              INTEGER DEFAULT 0,
    category                TEXT,
    last_updated            INTEGER,
    fetched_at              TEXT NOT NULL,
    updated_at              TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_date_utc   ON economic_events(date_utc);
CREATE INDEX IF NOT EXISTS idx_currency   ON economic_events(currency);
CREATE INDEX IF NOT EXISTS idx_impact     ON economic_events(impact);
CREATE INDEX IF NOT EXISTS idx_country    ON economic_events(country_code);
CREATE INDEX IF NOT EXISTS idx_event_id   ON economic_events(event_id);
CREATE INDEX IF NOT EXISTS idx_name       ON economic_events(name);
CREATE INDEX IF NOT EXISTS idx_updated_at ON economic_events(updated_at);
"""


def setup(db_path=None):
    conn = get_conn(db_path)
    conn.executescript(DDL)
    conn.commit()
    conn.close()
    print(f"Database initialized: {db_path or DB_PATH}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize ecocal SQLite database")
    parser.add_argument("--db", default=None, help="Path to SQLite database")
    args = parser.parse_args()
    setup(args.db)
