"""
التشغيل:  python -m jobbot.main            (يجمع + يرسل إذا حان موعد 8 أو 18)
          python -m jobbot.main --send-now (يرسل فوراً)
          python -m jobbot.main --dry-run  (لا يرسل، يحفظ digest_preview.html)
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from . import config, digest
from .filters import classify, dedupe
from .sources import Http, all_sources

STATE = Path("state.json")


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"seen": {}, "pending": [], "last_slot": None, "health": {}}


def save_state(st: dict) -> None:
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def current_slot(now: datetime) -> datetime:
    """آخر موعد إرسال (8 أو 18) مرّ حتى الآن."""
    today = [now.replace(hour=h, minute=0, second=0, microsecond=0) for h in sorted(config.DIGEST_HOURS)]
    past = [t for t in today if t <= now]
    if past:
        return past[-1]
    return (now - timedelta(days=1)).replace(hour=max(config.DIGEST_HOURS), minute=0, second=0, microsecond=0)


def collect() -> tuple[list[dict], dict]:
    http = Http()
    health, raw = {}, []

    def run(item):
        name, fn = item
        try:
            jobs = fn(http)
            return name, jobs, None
        except Exception as e:  # noqa: BLE001
            return name, [], f"{type(e).__name__}: {e}"

    srcs = all_sources()
    linkedin = [s for s in srcs if s[0] == "LinkedIn"]
    others = [s for s in srcs if s[0] != "LinkedIn"]
    with ThreadPoolExecutor(max_workers=6) as ex:
        futures = [ex.submit(run, s) for s in others]
        results = [run(s) for s in linkedin] + [f.result() for f in futures]   # LinkedIn ببطء وبالتسلسل

    for name, jobs, err in results:
        meta = [j for j in jobs if j.source == "__meta__"]
        jobs = [j for j in jobs if j.source != "__meta__"]
        health[name] = {"ok": err is None, "count": len(jobs), "error": err or ""}
        if meta:
            health[name]["error"] = "لم أجد لوحة توظيف لـ: " + meta[0].snippet
        raw += jobs
        print(f"[{'OK ' if err is None else 'ERR'}] {name}: {len(jobs)} {err or ''}", file=sys.stderr)

    kept = dedupe([d for d in (classify(j) for j in raw) if d])
    return kept, health


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--send-now", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    tz = ZoneInfo(config.TIMEZONE)
    now = datetime.now(tz)
    st = load_state()

    jobs, health = collect()
    first_run = not st["seen"]
    new = [d for d in jobs if d["id"] not in st["seen"]]
    for d in new:
        st["seen"][d["id"]] = now.date().isoformat()
    pending_ids = {d["id"] for d in st["pending"]}
    st["pending"] += [d for d in new if d["id"] not in pending_ids]
    st["health"] = health
    print(f"new={len(new)} pending={len(st['pending'])} first_run={first_run}", file=sys.stderr)

    # تنظيف الذاكرة القديمة
    cutoff = (now - timedelta(days=config.SEEN_TTL_DAYS)).date().isoformat()
    st["seen"] = {k: v for k, v in st["seen"].items() if v >= cutoff}

    slot = current_slot(now)
    slot_key = slot.strftime("%Y-%m-%dT%H")
    due = args.send_now or args.dry_run or st.get("last_slot") != slot_key
    if due:
        label = slot.strftime("%Y-%m-%d") + (" صباحاً" if slot.hour < 12 else " مساءً")
        subject, body = digest.build(st["pending"], health, label)
        if args.dry_run:
            Path("digest_preview.html").write_text(body, encoding="utf-8")
            print(f"DRY RUN: {subject} -> digest_preview.html", file=sys.stderr)
        else:
            digest.send(subject, body)
            print(f"SENT: {subject}", file=sys.stderr)
            st["pending"] = []
            st["last_slot"] = slot_key
    if not args.dry_run:
        save_state(st)
    return 0


if __name__ == "__main__":
    sys.exit(main())
