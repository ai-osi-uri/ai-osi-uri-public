#!/usr/bin/env python3
"""Private run journal and dispatcher for app development. Python 3.9+."""
import argparse
from contextlib import contextmanager, redirect_stdout
from datetime import datetime, timedelta, timezone
import io
import json
import math
import os
from pathlib import Path
import re
import secrets
import statistics
import sys
import tempfile
import time

sys.dont_write_bytecode = True
JST = timezone(timedelta(hours=9))
FIELDS = ("questions", "rebuilds", "rework", "defects", "cost_usd")
DIMENSIONS = ("platform", "scope", "delivery", "risk", "clock")


def emit(data):
    print(json.dumps(data, ensure_ascii=False, allow_nan=False))


def save(file, data):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=file.parent,
                                     delete=False) as f:
        json.dump(data, f, allow_nan=False)
    os.replace(f.name, file)


def read(file):
    return json.loads(file.read_text(encoding="utf-8"))


def start(home, args):
    p = argparse.ArgumentParser(prog="app_flow.py start")
    p.add_argument("--scope", choices=["minor", "feature", "demo", "new"], required=True)
    p.add_argument("--platform", choices=["web", "ios", "android", "multi", "desktop", "other"],
                   required=True)
    p.add_argument("--delivery", choices=["live", "local"], required=True)
    p.add_argument("--risk", choices=["normal", "high"], default="high")
    p.add_argument("--requested-at", help="ISO-8601 with UTC offset, if known")
    a = p.parse_args(args)
    now = time.time()
    ts = now
    if a.requested_at:
        when = datetime.fromisoformat(a.requested_at.replace("Z", "+00:00"))
        if not when.tzinfo or not (0 < when.timestamp() <= now):
            raise ValueError("request timestamp must have an offset and not be in the future")
        ts = when.timestamp()
    run = secrets.token_hex(10)
    folder = home / run
    folder.mkdir(mode=0o700, parents=True)
    record = dict(schema=1, start=ts, clock="request" if a.requested_at else "work",
                  platform=a.platform, scope=a.scope, delivery=a.delivery, risk=a.risk,
                  status="open", checks={}, counts={}, annotations={})
    save(folder / "run.json", record)
    emit({"run": run, "clock": record["clock"]})


@contextmanager
def edit(folder):
    """One coordinator per run. Long checks release the lock between start and receipt."""
    file = folder / "run.json"
    from flow_parallel import locked
    with locked(file):
        r = read(file)
        if r["schema"] != 1 or r["status"] != "open":
            raise ValueError("run is closed or incompatible")
        yield r
        save(file, r)


def count(r, key, value=1):
    r["counts"][key] = r["counts"].get(key, 0) + value


def check(folder, args):
    import flow_cache
    from flow_parallel import locked
    p = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    p.add_argument("--slot", default="default")
    p.add_argument("--resume-stopped", action="store_true")
    opts, rest = p.parse_known_args(args)
    if not re.fullmatch("[a-zA-Z0-9_-]{1,40}", opts.slot) or "--" not in rest:
        raise ValueError("use an opaque slot and -- before the command")
    a = flow_cache.parse_args(["run", "--store", str(folder.parent / "cache"), *rest])
    a.store = folder.parent / "cache"
    slot = a.check + "." + opts.slot
    with locked(folder / ("check-" + slot)):
        return execute_check(folder, slot, a, opts.resume_stopped, flow_cache)


def execute_check(folder, slot, a, resume, flow_cache):
    with edit(folder) as r:
        a.high_risk = a.high_risk or r["risk"] == "high"
        if r["checks"].get(slot) == "running":
            if not resume:
                raise ValueError("verify the old check has stopped before resuming")
            count(r, "interrupted_checks")
        if resume or r["checks"].get(slot) == "failed":
            a.fresh = True
        r["checks"][slot] = "running"
    event = None
    try:
        event = flow_cache.run_check(**vars(a))
    finally:
        with edit(folder) as r:
            ok = event and event["exit_code"] == 0
            r["checks"][slot] = "ok" if ok else "failed"
            count(r, "checks")
            if not ok:
                count(r, "check_failures")
            if event:
                count(r, "cache_" + event["cache"])
                count(r, "check_ms", event["duration_ms"])
                count(r, a.check + "_" + event["cache"] + "_ms", event["duration_ms"])
                count(r, a.check + "_" + event["cache"] + "_n")
                if a.check == "build" and event["cache"] != "hit":
                    count(r, "builds_run")
    print(json.dumps(event), file=sys.stderr)
    return event["exit_code"]


def plan(folder, args):
    import flow_parallel
    buf = io.StringIO()
    with redirect_stdout(buf):
        result = flow_parallel.main(["--state", str(folder / "plan.json"), *args])
    if result:
        raise ValueError("plan command rejected")
    return json.loads(buf.getvalue())


def coordinate(folder, r, args):
    if not args:
        raise ValueError("plan subcommand required")
    action = args[0]
    if action.startswith("-"):
        raise ValueError("expected plan action")
    if action == "init" and (folder / "plan.json").exists():
        raise ValueError("resume the existing plan")
    if action == "init":
        if len(args) != 2:
            raise ValueError("expected one local plan")
        doc = read(Path(args[1]))
        if not isinstance(doc, dict):
            raise ValueError("invalid plan")
        if r["delivery"] == "local" and any(isinstance(t, dict) and t.get("kind") == "deploy"
                                             for t in doc.get("tasks", [])):
            raise ValueError("local run cannot contain deployments")
    if action == "dispatch":
        if r["delivery"] != "live" or any(v != "ok" for v in r["checks"].values()):
            args = [*args, "--no-release"]
    status = plan(folder, args)
    if action == "dispatch":
        n = len(status["dispatch"])
        if n > 1:
            count(r, "parallel_batches")
        if n and "pending" in status["tasks"].values():
            count(r, "during_release", n)
    if action == "deploy":
        r["waiting_since"] = time.time()
    if action == "confirm":
        if "waiting_since" in r:
            count(r, "release_wait_s", round(time.time() - r.pop("waiting_since"), 2))
        if any(status["tasks"][k] == "failed" for k in status["receipts"]):
            count(r, "release_failures")
    if action == "retry":
        count(r, "retries")
    return status


def finish(folder, r, args):
    p = argparse.ArgumentParser(prog="app_flow.py RUN finish")
    p.add_argument("--verified", action="store_true", required=True)
    for field in FIELDS:
        p.add_argument("--" + field.replace("_", "-"), type=float if field == "cost_usd" else int)
    stats = vars(p.parse_args(args))
    for field in FIELDS:
        v = stats[field]
        if v is not None:
            if v < 0 or not math.isfinite(v):
                raise ValueError("invalid measurement")
            r["annotations"][field] = v
    if any(v != "ok" for v in r["checks"].values()):
        raise ValueError("resolve failed or in-progress checks")
    if (folder / "plan.json").exists() or r["delivery"] == "live":
        st = plan(folder, ["status"])
        if not st["complete"]:
            raise ValueError("plan unfinished")
        if r["delivery"] == "live" and not st["receipts"]:
            raise ValueError("missing verified deployment receipt")
    end = time.time()
    if end < r["start"]:
        raise ValueError("invalid local clock")
    r.update(status="verified", end=end)
    return {"status": "verified", "elapsed_s": round(end - r["start"], 2),
            "counts": r["counts"], "measured": r["annotations"]}

def month(ts):
    return datetime.fromtimestamp(ts, JST).strftime("%Y-%m")


def valid_number(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def validate_report_row(r):
    if r["schema"] != 1 or r["status"] not in ("open", "cancelled", "verified"):
        raise ValueError
    for field, choices in (
        ("platform", ("web", "ios", "android", "multi", "desktop", "other")),
        ("scope", ("minor", "feature", "demo", "new")),
        ("delivery", ("live", "local")), ("risk", ("normal", "high")),
        ("clock", ("request", "work")),
    ):
        if r[field] not in choices:
            raise ValueError
    if not valid_number(r["start"]) or r["start"] == 0:
        raise ValueError
    month(r["start"])
    if r["status"] != "open":
        if not valid_number(r["end"]) or r["end"] < r["start"]:
            raise ValueError
        month(r["end"])
    elif "end" in r:
        raise ValueError
    if not isinstance(r["annotations"], dict) or not isinstance(r["counts"], dict):
        raise ValueError
    for k, v in r["annotations"].items():
        if k not in FIELDS or not valid_number(v) or (k != "cost_usd" and type(v) is not int):
            raise ValueError
    if not all(valid_number(v) for v in r["counts"].values()):
        raise ValueError


def report(home, args):
    """Calendar-month cohorts. Never emit run identifiers, arguments, paths or receipts."""
    p = argparse.ArgumentParser(prog="app_flow.py report")
    p.add_argument("--month", help="completed month in Japan, default last month")
    a = p.parse_args(args)
    first = datetime.now(JST).date().replace(day=1)
    if a.month:
        if not re.fullmatch(r"\d{4}-\d{2}", a.month):
            raise ValueError("use YYYY-MM")
        first = datetime.strptime(a.month, "%Y-%m").date()
    else:
        first = (first - timedelta(days=1)).replace(day=1)
    months = [(first - timedelta(days=1)).strftime("%Y-%m"), first.strftime("%Y-%m")]
    groups = {}
    # Exclusive JST boundaries. A completion exactly at midnight belongs to the next month.
    next_first = (first + timedelta(days=32)).replace(day=1)
    ends = {m: datetime(d.year, d.month, 1, tzinfo=JST).timestamp()
            for m, d in zip(months, (first, next_first))}
    now = time.time()
    snapshots = {m: 0 if boundary <= now else None for m, boundary in ends.items()}
    counts = {"open": 0, "invalid": 0, "cancelled": {k: 0 for k in months},
              "open_at_month_end": snapshots, "invalid_by_end_month": {k: 0 for k in months},
              "invalid_unattributed": 0}
    for folder in home.glob("*"):
        if not re.fullmatch("[0-9a-f]{20}", folder.name):
            continue
        end_month = None
        try:
            if folder.is_symlink() or (folder / "run.json").is_symlink():
                raise ValueError
            r = read(folder / "run.json")
            if isinstance(r, dict) and valid_number(r.get("end")):
                end_month = month(r["end"])
            validate_report_row(r)
        except (ValueError, OverflowError, TypeError, OSError, KeyError, AttributeError):
            if end_month is None:
                counts["invalid_unattributed"] += 1
            elif end_month in months:
                counts["invalid_by_end_month"][end_month] += 1
            else:
                continue
            counts["invalid"] += 1
            continue

        # Only validated records may contribute to any measurement or snapshot.
        for m, boundary in ends.items():
            if snapshots[m] is not None and r["start"] < boundary <= r.get("end", math.inf):
                snapshots[m] += 1
        if r["status"] == "open":
            counts["open"] += 1
            continue
        if end_month not in months:
            continue
        if r["status"] == "cancelled":
            counts["cancelled"][end_month] += 1
            continue
        key = tuple(r[k] for k in DIMENSIONS)
        group = groups.setdefault((key, end_month), {"values": {}, "totals": {}})
        for k, v in {"elapsed_s": r["end"] - r["start"], **r["annotations"]}.items():
            group["values"].setdefault(k, []).append(v)
        for k, v in r["counts"].items():
            group["totals"][k] = group["totals"].get(k, 0) + v
    cohorts = []
    for (key, m), g in sorted(groups.items()):
        medians = {k: {"n": len(v), "median": round(statistics.median(v), 3)}
                   for k, v in g["values"].items()}
        cohorts.append(dict(zip(DIMENSIONS, key), month=m, measurements=medians,
                            recorded_totals=g["totals"]))
    emit({"months_jst": months, "available": home.is_dir(), **counts, "cohorts": cohorts})


def main(argv):
    home = Path(os.environ.get("APP_FLOW_HOME") or Path.home() / ".osi-app-flow").expanduser()
    if not home.is_absolute():
        raise ValueError("use an absolute private APP_FLOW_HOME outside the app")
    if not argv or argv[0] in ("-h", "--help"):
        print("app_flow.py start|report [options] or RUN plan|component|check|status|finish|cancel")
        return 0
    if home.is_symlink():
        raise ValueError("choose a private directory")
    if argv[0] == "report":
        report(home, argv[1:])
        return 0
    home.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name == "posix" and (home.stat().st_uid != os.getuid() or home.stat().st_mode & 0o077):
        raise ValueError("use a private, owner-only APP_FLOW_HOME")
    if argv[0] == "start":
        start(home, argv[1:])
        return 0
    run, cmd, *args = argv
    folder = home / run
    if not re.fullmatch("[0-9a-f]{20}", run) or folder.is_symlink() or not folder.is_dir():
        raise ValueError("unknown run")
    if cmd == "status":
        emit(read(folder / "run.json"))
        return 0
    if cmd == "check":
        return check(folder, args)
    with edit(folder) as r:
        if cmd == "plan":
            data = coordinate(folder, r, args)
        elif cmd == "component":
            import flow_component
            if not args:
                raise ValueError("component action required")
            code = flow_component.main(args)
            if not code and args[0] in ("adopt", "rollback"):
                count(r, "component_" + args[0] + "_calls")
            return code
        elif cmd == "cancel" and not args:
            tasks = plan(folder, ["status"])["tasks"] if (folder / "plan.json").exists() else {}
            if ("running" in r["checks"].values() or "waiting_since" in r or
                    any(v in ("running", "pending") for v in tasks.values())):
                raise ValueError("unresolved check or delivery")
            r.update(status="cancelled", end=time.time())
            data = {"status": "cancelled"}
        elif cmd == "finish":
            data = finish(folder, r, args)
        else:
            raise ValueError("unknown action")
    emit(data)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ImportError, OSError, ValueError, KeyError, TypeError, OverflowError) as err:
        print(f"app flow: {err}", file=sys.stderr)
        sys.exit(2)
