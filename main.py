#!/usr/bin/env python3
"""
CLI Alarm Clock
Supports add / list / remove commands with timezone-aware scheduling.
Past-time alarms are automatically pushed to the next day.
"""

import json
import os
import re
import sys
import threading
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# ── Storage ──────────────────────────────────────────────────────────────────

STORAGE_FILE = os.path.join(os.path.dirname(__file__), "alarms.json")


def load_alarms() -> dict:
    if os.path.exists(STORAGE_FILE):
        with open(STORAGE_FILE) as f:
            return json.load(f)
    return {}


def save_alarms(alarms: dict) -> None:
    with open(STORAGE_FILE, "w") as f:
        json.dump(alarms, f, indent=2)


def next_id(alarms: dict) -> str:
    if not alarms:
        return "1"
    return str(max(int(k) for k in alarms) + 1)


# ── Validation ───────────────────────────────────────────────────────────────

TIME_PATTERN = re.compile(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?$")


def parse_time(raw: str) -> tuple[int, int, int] | None:
    """Return (hour, minute, second) or None if invalid."""
    m = TIME_PATTERN.match(raw.strip())
    if not m:
        return None
    h, mi, s = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    if not (0 <= h <= 23 and 0 <= mi <= 59 and 0 <= s <= 59):
        return None
    return h, mi, s


def parse_timezone(raw: str) -> ZoneInfo | None:
    """Return a ZoneInfo object or None if invalid."""
    try:
        return ZoneInfo(raw.strip())
    except (ZoneInfoNotFoundError, KeyError):
        return None


def local_tz() -> ZoneInfo:
    return ZoneInfo(datetime.now().astimezone().tzname() or "Asia/Kolkata")


# ── Past-time guard ──────────────────────────────────────────────────────────

def resolve_alarm_datetime(h: int, mi: int, s: int, tz: ZoneInfo) -> datetime:
    """
    Build a timezone-aware datetime for the requested HH:MM:SS.
    If that moment has already passed today, roll forward to tomorrow.
    """
    now = datetime.now(tz)
    candidate = now.replace(hour=h, minute=mi, second=s, microsecond=0)
    if candidate <= now:
        candidate += timedelta(days=1)
        print(f"  ⏩  That time has already passed today — alarm set for tomorrow ({candidate.strftime('%Y-%m-%d')}).")
    return candidate


# ── Audio (graceful degradation) ─────────────────────────────────────────────

def _try_play_sound() -> bool:
    """Attempt to emit a beep. Returns True if successful."""
    # 1. Try the 'beepy' package
    try:
        import winsound  # type: ignore
        winsound.PlaySound("*", winsound.SND_ALIAS)
        return True
    except ImportError:
        pass

    # 2. Try terminal bell
    try:
        sys.stdout.write("\a")
        sys.stdout.flush()
        return True
    except Exception:
        pass

    return False


# ── Alarm monitor ─────────────────────────────────────────────────────────────

_monitor_started = False
_monitor_lock = threading.Lock()


def _monitor_loop() -> None:
    while True:
        time.sleep(1)
        alarms = load_alarms()
        changed = False
        for alarm_id, alarm in alarms.items():
            if alarm["status"] != "pending":
                continue
            tz = ZoneInfo(alarm["timezone"])
            fire_at = datetime.fromisoformat(alarm["fire_at"]).replace(tzinfo=tz)
            if datetime.now(tz) >= fire_at:
                alarm["status"] = "triggered"
                changed = True
                _ring(alarm_id, alarm)
        if changed:
            save_alarms(alarms)


def _ring(alarm_id: str, alarm: dict) -> None:
    fire_at = datetime.fromisoformat(alarm["fire_at"])
    print(
        f"\n\n🔔  Alarm #{alarm_id} — time's up!  "
        f"[{fire_at.strftime('%H:%M:%S')} {alarm['timezone']}]\n"
    )
    if not _try_play_sound():
        print("  (No audio package found — install 'beepy' for sound alerts.)")
    print(">>> ", end="", flush=True)  # re-draw prompt


def ensure_monitor_running() -> None:
    global _monitor_started
    with _monitor_lock:
        if not _monitor_started:
            t = threading.Thread(target=_monitor_loop, daemon=True)
            t.start()
            _monitor_started = True


# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_add() -> None:
    # --- Time input loop ---
    while True:
        raw_time = input("  Enter time (HH:MM or HH:MM:SS): ").strip()
        parsed = parse_time(raw_time)
        if parsed:
            h, mi, s = parsed
            break
        print("  ✖  Invalid time format. Expected HH:MM or HH:MM:SS with valid ranges.")

    # --- Timezone input loop ---
    while True:
        raw_tz = input("  Enter timezone (e.g. Asia/Kolkata, UTC) [leave blank for local]: ").strip()
        if raw_tz == "":
            tz = datetime.now().astimezone().tzinfo
            tz_name = datetime.now().astimezone().strftime("%Z")
            try:
                tz = ZoneInfo(datetime.now().astimezone().tzname())
            except Exception:
                tz = ZoneInfo("Asia/Kolkata")
                tz_name = "Asia/Kolkata"
            print(f"  ℹ  Using local timezone: {tz_name}")
            break
        tz = parse_timezone(raw_tz)
        if tz:
            tz_name = raw_tz
            break
        print("  ✖  Invalid timezone. Please use a valid IANA name (e.g. America/New_York).")

    # --- Resolve datetime with past-time guard ---
    fire_at = resolve_alarm_datetime(h, mi, s, tz)

    # --- Persist ---
    alarms = load_alarms()
    alarm_id = next_id(alarms)
    alarms[alarm_id] = {
        "time": f"{h:02d}:{mi:02d}:{s:02d}",
        "timezone": str(tz),
        "fire_at": fire_at.replace(tzinfo=None).isoformat(),
        "status": "pending",
    }
    save_alarms(alarms)
    print(f"  ✔  Alarm #{alarm_id} set for {fire_at.strftime('%Y-%m-%d %H:%M:%S')} {tz}.")


def cmd_list() -> None:
    alarms = load_alarms()
    if not alarms:
        print("  No alarms set.")
        return

    col = "{:<6} {:<15} {:<12} {:<25} {:<10}"
    print()
    print(col.format("ID", "Date", "Time", "Timezone", "Status"))
    print("─" * 75)
    for alarm_id, alarm in sorted(alarms.items(), key=lambda x: int(x[0])):
        fire_at = datetime.fromisoformat(alarm["fire_at"])
        print(col.format(
            f"#{alarm_id}",
            fire_at.strftime("%Y-%m-%d"),
            fire_at.strftime("%H:%M:%S"),
            alarm["timezone"],
            alarm["status"],
        ))
    print()


def cmd_remove() -> None:
    raw = input("  Enter alarm ID to remove: ").strip().lstrip("#")
    alarms = load_alarms()
    if raw not in alarms:
        print(f"  ✖  No alarm found with ID #{raw}. Use 'list' to see active alarms.")
        return
    del alarms[raw]
    save_alarms(alarms)
    print(f"  ✔  Alarm #{raw} removed.")


# ── Help & REPL ───────────────────────────────────────────────────────────────

COMMANDS = {
    "add": cmd_add,
    "list": cmd_list,
    "remove": cmd_remove,
}

HELP_TEXT = """
Commands:
  add      — set a new alarm
  list     — show all alarms
  remove   — remove an alarm by ID
  help     — show this message
  exit     — quit
"""


def main() -> None:
    print("🕐  Alarm Clock  —  type 'help' for commands.")
    ensure_monitor_running()

    while True:
        try:
            raw = input(">>> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not raw:
            continue
        if raw in ("exit", "quit"):
            print("Bye!")
            break
        if raw == "help":
            print(HELP_TEXT)
        elif raw in COMMANDS:
            try:
                COMMANDS[raw]()
            except KeyboardInterrupt:
                print("\n  (Cancelled)")
        else:
            print(f"  Unknown command '{raw}'. Type 'help' for available commands.")


if __name__ == "__main__":
    main()