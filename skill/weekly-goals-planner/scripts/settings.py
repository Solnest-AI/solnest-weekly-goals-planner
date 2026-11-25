#!/usr/bin/env python3
"""The member's own settings for the weekly-goals-planner skill.

    <python> scripts/settings.py                 print the settings in use (read-only)
    <python> scripts/settings.py --save '{...}'  save one or more settings (a JSON object)

The settings live OUTSIDE the skill folder, in ~/.solnest/weekly-goals-planner/settings.json,
so no update, repair or reinstall can touch them. The weekly log sits beside them
(weekly-goals.md) unless "log_file" names another place.

    timezone        IANA name, for example "America/Chicago"
    email_account   the Google account to use when more than one is connected ("" = the default)
    write_calendar  {"name": ..., "id": ...}  the one calendar new blocks are created on
    read_calendars  [{"name": ..., "id": ...}, ...]  calendars read for busy time
    key_people      names or email addresses whose mail is always worth a look
    log_file        where the weekly log is kept ("" = beside the settings)

A missing or damaged settings file is never an error here: the defaults are used and a
warning is printed, so a typo in the file can never look like a broken release.
Standard library only, Python 3.9+. SOLNEST_HOME=<folder> moves ~/.solnest (tests only).
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

NAME = "weekly-goals-planner"
DEFAULTS = {
    "timezone": "",
    "email_account": "",
    "write_calendar": {"name": "", "id": ""},
    "read_calendars": [],
    "key_people": [],
    "log_file": "",
}


def folder() -> Path:
    home = Path(os.environ.get("SOLNEST_HOME") or (Path.home() / ".solnest")).expanduser()
    return home / NAME


def _clean(key: str, value):
    """The value if it has the right shape for this setting, else None."""
    want = DEFAULTS[key]
    if isinstance(want, str):
        return value.strip() if isinstance(value, str) else None
    if isinstance(want, dict):
        if not isinstance(value, dict):
            return None
        return {k: str(value.get(k) or "").strip() for k in ("name", "id")}
    if not isinstance(value, list):
        return None
    if key == "read_calendars":
        out = []
        for item in value:
            if isinstance(item, str):
                item = {"name": item, "id": ""}
            if isinstance(item, dict) and (item.get("name") or item.get("id")):
                out.append({k: str(item.get(k) or "").strip() for k in ("name", "id")})
        return out
    return [str(v).strip() for v in value if str(v).strip()]


def load() -> tuple[dict, list[str]]:
    """(settings with every key present, warnings)."""
    path = folder() / "settings.json"
    settings = json.loads(json.dumps(DEFAULTS))
    warnings: list[str] = []
    if not path.is_file():
        return settings, warnings
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict):
            raise ValueError("not a JSON object")
    except (OSError, ValueError) as e:
        warnings.append(f"{path} could not be read ({type(e).__name__}); the defaults are in use. "
                        f"Fix the file or save the settings again.")
        return settings, warnings
    for key in DEFAULTS:
        if key in raw:
            value = _clean(key, raw[key])
            if value is None:
                warnings.append(f'"{key}" in {path} has the wrong shape and was ignored.')
            else:
                settings[key] = value
    return settings, warnings


def log_file(settings: dict) -> Path:
    if settings["log_file"]:
        return Path(settings["log_file"]).expanduser()
    return folder() / "weekly-goals.md"


def report() -> dict:
    settings, warnings = load()
    cal = settings["write_calendar"]
    return {
        "settings_file": str(folder() / "settings.json"),
        "first_run": not (cal["name"] or cal["id"]),
        "settings": settings,
        "log_file": str(log_file(settings)),
        "my_instructions": str(folder() / "my-instructions.md"),
        "warnings": warnings,
    }


def save(text: str) -> list[str]:
    """Merge a JSON object of settings into the file. Returns the keys saved."""
    try:
        new = json.loads(text)
    except ValueError as e:
        raise SystemExit(f"[settings] that is not valid JSON ({e}); nothing was saved")
    if not isinstance(new, dict) or not new:
        raise SystemExit("[settings] give one JSON object, for example {\"timezone\": \"America/Chicago\"}; nothing was saved")
    unknown = sorted(set(new) - set(DEFAULTS))
    if unknown:
        raise SystemExit(f"[settings] unknown setting(s): {', '.join(unknown)}; nothing was saved. "
                         f"Known: {', '.join(DEFAULTS)}")
    cleaned = {}
    for key, value in new.items():
        cleaned[key] = _clean(key, value)
        if cleaned[key] is None:
            raise SystemExit(f'[settings] "{key}" has the wrong shape; nothing was saved')
    settings, _ = load()
    settings.update(cleaned)
    path = folder() / "settings.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    return sorted(cleaned)


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Show or save your weekly-goals-planner settings.")
    ap.add_argument("--save", metavar="JSON", help="a JSON object of the settings to save")
    args = ap.parse_args()
    if args.save is not None:
        saved = save(args.save)
        print(f"[settings] saved: {', '.join(saved)}", file=sys.stderr)
    r = report()
    for w in r["warnings"]:
        print(f"[settings] warning: {w}", file=sys.stderr)
    print(json.dumps(r, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
