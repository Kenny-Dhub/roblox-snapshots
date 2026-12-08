#!/usr/bin/env python3
"""Choose which universe IDs get the hourly snapshot.

Tracked = (IDs on today's charts + IDs tracked before) minus excluded IDs,
keeping only games whose latest snapshot says they were created within
--max-age-days. IDs with no snapshot yet are kept so they get a first one;
older games drop out after that single snapshot. Games the API has reported
missing (deleted or moderated) in --missing-runs runs since their last full snapshot
also drop out; they come back if a chart lists them again and they answer.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def read_ids(path: Path) -> list:
    if not path.exists():
        return []
    ids = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line.isdigit():
            ids.append(line)
    return ids


MISSING = "universe missing from response"


def missing_counts(errors_dir: Path) -> dict:
    """uid -> list of UTC times the games endpoint answered without that universe."""
    out = {}
    if not errors_dir or not errors_dir.is_dir():
        return out
    for path in sorted(errors_dir.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if rec.get("stage") == "games" and MISSING in str(rec.get("error", "")):
                out.setdefault(str(rec.get("target")), []).append(str(rec.get("at", "")))
    return out


def latest_observed(history_dir: Path, uid: str) -> str:
    path = history_dir / (uid + ".jsonl")
    last = ""
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                # Rows holding only a favorites count were written for games the games endpoint no longer returns.
                if row.get("playing") is not None or row.get("visits") is not None:
                    last = row.get("observed_at") or last
    return last


def latest_created(history_dir: Path, uid: str):
    path = history_dir / (uid + ".jsonl")
    if not path.exists():
        return None, False
    created = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            created = json.loads(line).get("created") or created
    if not created:
        return None, True
    text = created.replace("Z", "+00:00")
    if "." in text:  # Roblox sends 1-7 fractional digits; keep seconds only
        head, rest = text.split(".", 1)
        digits = len(rest) - len(rest.lstrip("0123456789"))
        text = head + rest[digits:]
    return datetime.fromisoformat(text).astimezone(timezone.utc), True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chart-ids", type=Path, required=True)
    parser.add_argument("--tracked", type=Path, required=True, help="read and rewritten in place")
    parser.add_argument("--exclude", type=Path, required=True)
    parser.add_argument("--history-dir", type=Path, required=True)
    parser.add_argument("--max-age-days", type=int, default=60)
    parser.add_argument("--errors-dir", type=Path, help="data/errors; enables dropping games reported missing")
    parser.add_argument("--missing-runs", type=int, default=3)
    args = parser.parse_args()

    now = datetime.now(timezone.utc)
    excluded = set(read_ids(args.exclude))
    candidates = []
    for uid in read_ids(args.chart_ids) + read_ids(args.tracked):
        if uid not in candidates and uid not in excluded:
            candidates.append(uid)

    missing = missing_counts(args.errors_dir) if args.errors_dir else {}
    kept, dropped, gone = [], 0, 0
    for uid in candidates:
        if uid in missing:
            since = latest_observed(args.history_dir, uid)
            if sum(1 for at in missing[uid] if at > since) >= args.missing_runs:
                gone += 1
                continue
        created, seen = latest_created(args.history_dir, uid)
        if not seen or created is None or (now - created).days <= args.max_age_days:
            kept.append(uid)
        else:
            dropped += 1

    args.tracked.parent.mkdir(parents=True, exist_ok=True)
    args.tracked.write_text("".join(uid + "\n" for uid in sorted(kept, key=int)), encoding="utf-8")
    print(json.dumps({"tracked": len(kept), "dropped_old": dropped, "dropped_missing": gone,
                      "excluded": len(excluded)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
