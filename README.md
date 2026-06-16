# CLI Alarm Clock

A lightweight, timezone-aware alarm clock that runs entirely in your terminal. No GUI, no dependencies beyond Python's standard library — just set an alarm and walk away.

---

## Features

- **24-hour time input** with optional seconds (`HH:MM` or `HH:MM:SS`)
- **IANA timezone support** — set alarms in any timezone, or default to local (Asia/Kolkata)
- **Past-time guard** — if the requested time has already passed today, the alarm is automatically scheduled for the same time tomorrow
- **Persistent storage** — alarms survive process restarts via a local JSON file
- **Background monitor** — a daemon thread checks every second and fires alarms without blocking the prompt
- **Audio alert** — attempts to play a sound via `winsound` (Windows) or the terminal bell; prints the alarm message regardless
- **Clean REPL** — simple command-driven interface with input validation and clear error messages

---

## Requirements

| Requirement | Version |
|-------------|---------|
| Python | 3.9 or later |
| OS | Windows, macOS, Linux |

No third-party packages are required. The `zoneinfo` module used for timezone handling is part of the Python standard library since 3.9.

> **Optional:** On Windows, audio alerts use the built-in `winsound` module (no install needed). On other platforms, a terminal bell (`\a`) is used as a fallback.

---

## Installation

1. Clone or download the repository.
2. Ensure Python 3.9+ is installed:
   ```bash
   python3 --version
   ```
3. No further setup is required.

---

## Usage

Start the clock:

```bash
python3 main.py
```

You will be dropped into an interactive prompt:

```
🕐  Alarm Clock  —  type 'help' for commands.
>>>
```

### Available commands

| Command | Description |
|---------|-------------|
| `add` | Set a new alarm |
| `list` | Display all alarms and their status |
| `remove` | Delete an alarm by its ID |
| `help` | Show the command reference |
| `exit` | Quit the program |

---

## Command Reference

### `add` — Set an alarm

Walks you through two prompts: time and timezone.

```
>>> add
  Enter time (HH:MM or HH:MM:SS): 14:30
  Enter timezone (e.g. Asia/Kolkata, UTC) [leave blank for local]: Asia/Kolkata
  ✔  Alarm #1 set for 2024-06-16 14:30:00 Asia/Kolkata.
```

**Time format rules:**

| Format | Example | Seconds |
|--------|---------|---------|
| `HH:MM` | `09:05` | Defaults to `00` |
| `HH:MM:SS` | `09:05:30` | As specified |

- Hours must be in the range `0–23`
- Minutes and seconds must be in the range `0–59`
- Invalid input triggers an error and re-prompts — only the invalid field is asked again

**Timezone rules:**

- Must be a valid [IANA timezone name](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones) (e.g. `UTC`, `America/New_York`, `Europe/London`)
- Leave blank to use the system's local timezone (Asia/Kolkata)
- Invalid timezone triggers an error and re-prompts

**Past-time guard:**

If the specified time has already passed for the current day in the chosen timezone, the alarm is automatically pushed to the next calendar day:

```
  ⏩  That time has already passed today — alarm set for tomorrow (2024-06-17).
  ✔  Alarm #2 set for 2024-06-17 00:15:00 UTC.
```

---

### `list` — View all alarms

Displays a table of every alarm with its ID, date, time, timezone, and current status.

```
>>> list

ID     Date            Time         Timezone                  Status
───────────────────────────────────────────────────────────────────────────
#1     2024-06-16      14:30:00     Asia/Kolkata              pending
#2     2024-06-17      00:15:00     UTC                       pending
```

**Status values:**

| Status | Meaning |
|--------|---------|
| `pending` | Alarm is scheduled and waiting to fire |
| `triggered` | Alarm has already fired |

If no alarms are set:

```
  No alarms set.
```

---

### `remove` — Delete an alarm

Prompts for an alarm ID and removes it permanently.

```
>>> remove
  Enter alarm ID to remove: 1
  ✔  Alarm #1 removed.
```

If the ID does not exist:

```
  ✖  No alarm found with ID #5. Use 'list' to see active alarms.
```

You may enter the ID with or without the `#` prefix (both `1` and `#1` are accepted).

---

## How It Works

### Storage

Alarms are saved to `alarms.json` in the same directory as the script. This file is created automatically on the first `add` and updated on every change. It persists across restarts, so pending alarms are still tracked even if the program is closed and reopened.

```json
{
  "1": {
    "time": "14:30:00",
    "timezone": "Asia/Kolkata",
    "fire_at": "2024-06-16T14:30:00",
    "status": "pending"
  }
}
```

### Background Monitor

When the program starts, a daemon thread is launched that polls `alarms.json` every second. When it detects that a pending alarm's scheduled time has been reached, it fires the alarm and marks it as `triggered`. Because the thread is a daemon, it stops automatically when the main process exits.

### Alarm Trigger

When an alarm fires, the following happens in order:

1. A prominent message is printed to the terminal:
   ```
   🔔  Alarm #1 — time's up!  [14:30:00 Asia/Kolkata]
   ```
2. An audio alert is attempted:
   - **Windows:** plays the system default sound via `winsound`
   - **Other platforms:** emits a terminal bell character (`\a`)
   - If both fail, the printed message alone serves as the notification
3. The alarm status is updated to `triggered` in `alarms.json`
4. The `>>>` prompt is redrawn so the REPL remains usable

---

## Project Structure

```
.
├── main.py   # Main application
└── alarms.json      # Auto-generated alarm store (created on first use)
```

---

## Known Limitations

- Alarms only fire while the program is running. If you close the terminal, no sound or message will play for scheduled alarms.
- A triggered alarm does not repeat. To re-schedule, use `remove` followed by `add`.
- On non-Windows systems, audio depends on the terminal's ability to handle the bell character (`\a`). Some terminals suppress it silently.

---
