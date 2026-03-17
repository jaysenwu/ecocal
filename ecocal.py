#!/usr/bin/env python3
# Copyright (c) 2026 Jaysen. Licensed under the MIT License.
# Project: ecocal-db — Economic Calendar Database Skill
"""
ecocal 统一入口 — 分发所有命令到各子脚本
用法: python3 ecocal.py <command> [subcommand] [options]

Commands:
  setup                       Initialize database
  sync                        Sync data (backfill + rolling update)
  today                       Show today's events
  week                        Show this week's events
  range <from> <to>           Show events in date range
  updated                     Show recently updated events
  stats                       Database statistics
  help                        Show help
  chart trend|surprise|compare|heatmap|deviation
  analyze deviation-report|cross-country|indicator-summary|week-ahead
"""
import sys
import os
import subprocess

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")

# Use Python 3.11 for ecocal compatibility
PYTHON_EXE = "/opt/homebrew/bin/python3.11"


def run_script(script, args):
    cmd = [PYTHON_EXE, os.path.join(SCRIPTS_DIR, script)] + args
    result = subprocess.run(cmd)
    sys.exit(result.returncode)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)

    command = sys.argv[1]
    rest = sys.argv[2:]

    # ── 单命令 ──────────────────────────────────────────────
    if command == "setup":
        run_script("setup_db.py", rest)

    elif command == "sync":
        run_script("sync.py", rest)

    elif command == "backfill":
        run_script("backfill.py", rest)

    elif command in ("today", "week", "range", "updated", "stats", "help"):
        run_script("query.py", [command] + rest)

    # ── chart ────────────────────────────────────────────────
    elif command == "chart":
        if not rest:
            print("Usage: ecocal chart <trend|surprise|compare|heatmap|deviation> [options]")
            sys.exit(1)
        run_script("chart.py", rest)

    # ── analyze ─────────────────────────────────────────────
    elif command == "analyze":
        if not rest:
            print("Usage: ecocal analyze <deviation-report|cross-country|indicator-summary|week-ahead> [options]")
            sys.exit(1)
        run_script("analyze.py", rest)

    else:
        print(f"Unknown command: {command}")
        print("Run 'ecocal help' for usage.")
        sys.exit(1)


if __name__ == "__main__":
    main()
