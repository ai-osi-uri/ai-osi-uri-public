#!/usr/bin/env python3
"""Offline coordinator. One trusted lead issues commands. It grants no permissions,
runs no supplied code and never contacts deployment services. A claim is durable:
inspect status on restart, never automatically reissue an unconfirmed operation.
"""
import argparse
from contextlib import contextmanager
from graphlib import TopologicalSorter
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata


def require(ok, message):
    if not ok:
        raise ValueError(message)


def label(value):
    require(isinstance(value, str) and re.fullmatch(r"[\w][\w.:@+-]{0,159}", value),
            "use opaque labels, not URLs, commands or credentials")
    return value


def positive(n):
    require(type(n) is int and n > 0, "expected positive integer")
    return n


def scope(path):
    require(isinstance(path, str), "expected project-relative path")
    path = unicodedata.normalize("NFKC", path).casefold().rstrip("/")
    if path == ".":
        return ""  # explicit whole repository
    require(path and not re.search(r'[\\*?:\x00-\x1f]', path)
            and all(s not in ("", ".", "..") and s == s.rstrip(" .") for s in path.split("/")),
            "use concrete relative paths without aliases")
    return path + "/"


def plan(doc):
    require(isinstance(doc, dict) and not doc.keys() - {"owner", "tasks", "limit", "budget"},
            "expected owner, tasks, optional limit and budget")
    owner = label(doc["owner"])
    limit = positive(doc.get("limit", 1))
    budget = positive(doc.get("budget", 1))
    require(isinstance(doc["tasks"], list) and doc["tasks"], "empty plan")
    jobs = {}
    for item in doc["tasks"]:
        require(isinstance(item, dict) and not item.keys() -
                {"id", "needs", "kind", "worker", "risk", "paths", "units"}, "unexpected task fields")
        key = label(item["id"])
        require(key not in jobs, "duplicate task")
        kind = item.get("kind", "work")
        require(kind in ("work", "integrate", "deploy"), "unknown task kind")
        worker = label(item.get("worker", key if kind == "work" else owner))
        require(kind == "work" or worker == owner, "integration and publication belong to the lead")
        needs, paths = item.get("needs", []), item.get("paths", [])
        require(isinstance(needs, list) and isinstance(paths, list), "expected lists")
        units = positive(item.get("units", 1))
        require(units <= budget, "task exceeds effort cap")
        jobs[key] = dict(kind=kind, worker=worker, units=units, paths=[scope(p) for p in paths],
                         needs=[label(n) for n in needs], state="waiting",
                         solo=not (kind == "work" and paths and item.get("risk") == "low"))
    graph = {k: j["needs"] for k, j in jobs.items()}
    require(all(n in jobs for deps in graph.values() for n in deps), "unknown dependency")
    # Reserve the scope of the full release while its external receipt is pending.
    for k in TopologicalSorter(graph).static_order():
        job = jobs[k]
        reserved = set(job["paths"])
        for parent in job["needs"]:
            reserved.update(jobs[parent]["reserved"])
        if not reserved or (job["kind"] == "work" and not job["paths"]):
            reserved.add("")  # unknown scope intersects everything
        job["reserved"] = sorted(reserved)
    return dict(version=1, owner=owner, limit=limit, budget=budget, jobs=jobs, receipts={}, issued=[], recovery=None)


def dispatch(state, args):
    jobs = state["jobs"]
    active = [j for j in jobs.values() if j["state"] == "running"]
    # A failed publication holds its lane through retry, even if an unrelated
    # branch finishes first. The single lead must reconcile that exact release.
    hold = state["recovery"] or next((k for k, j in jobs.items() if j["state"] == "pending"), None)
    limit = state["limit"] if args.limit is None else min(positive(args.limit), state["limit"])
    budget = state["budget"] if args.budget is None else min(positive(args.budget), state["budget"])
    assigned = []
    for key, job in jobs.items():
        if job["state"] != "waiting" or any(jobs[n]["state"] != "done" for n in job["needs"]):
            continue
        if len(active) >= limit or sum(j["units"] for j in active) + job["units"] > budget:
            continue
        if args.no_release and job["kind"] == "deploy":
            continue
        if job["solo"] and (active or (hold and hold != key)):
            continue
        if any(other["solo"] or job["worker"] == other["worker"] for other in active):
            continue
        reserved = [j["paths"] for j in active]
        if hold and hold != key:
            reserved.append(jobs[hold]["reserved"])
        if any(a.startswith(b) or b.startswith(a)
               for group in reserved for a in job["paths"] for b in group):
            continue
        job["state"] = "running"
        active.append(job)
        assigned.append(key)
    return assigned


def transition(state, args):
    if args.action == "dispatch":
        return dispatch(state, args)
    if args.action == "status":
        return []
    key = args.id
    job = state["jobs"][key]
    previous = job["state"]
    if args.action == "retry":
        require(previous == "failed", "reconcile failure before retry")
        state["receipts"].pop(key, None)
        job["state"] = "waiting"
    elif args.action == "finish":
        require(previous == "running" and job["kind"] != "deploy", "only active non-release work")
        job["state"] = args.result
    elif args.action == "unsent":
        require(previous == "running" and job["kind"] == "deploy", "only before submission")
        job["state"] = "failed"  # lead explicitly verified no external submission
    else:
        require(job["kind"] == "deploy", "not a deployment")
        receipt = {k: label(getattr(args, k)) for k in ("revision", "target", "deployment")}
        if args.action == "deploy":
            require(previous == "running", "need active release claim")
            identity = [receipt["target"], receipt["deployment"]]
            require(identity not in state["issued"], "already submitted")
            state["issued"].append(identity)
            state["receipts"][key] = receipt
            job["state"] = "pending"
        else:
            require(previous == "pending" and state["receipts"][key] == receipt,
                    "no matching pending deployment, verify target, revision and deployment ID")
            job["state"] = args.result
    if job["kind"] == "deploy":
        if job["state"] == "failed":
            state["recovery"] = key
        elif job["state"] == "done":
            state["recovery"] = None
    return []


@contextmanager
def locked(path):
    """Kernel-managed lock survives atomic replacement and releases on process exit."""
    with path.with_name(path.name + ".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def update(args):
    path = args.state
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not path.is_symlink(), "use a private local state file")
    with locked(path):
        if args.action == "init":
            require(not path.exists(), "state exists, resume with status")
            state = plan(json.loads(args.plan.read_text(encoding="utf8")))
            assigned = []
        else:
            state = json.loads(path.read_text(encoding="utf8"))
            require(state["version"] == 1, "unsupported state")
            assigned = transition(state, args)
        jobs = state["jobs"]
        report = dict(owner=state["owner"], dispatch=assigned,
                      tasks={k: j["state"] for k, j in jobs.items()},
                      kinds={k: j["kind"] for k, j in jobs.items()},
                      workers={k: j["worker"] for k, j in jobs.items()},
                      receipts=state["receipts"], recovery=state["recovery"],
                      complete=bool(jobs) and all(j["state"] == "done" for j in jobs.values()))
        if args.action != "status":
            out = tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False)
            try:
                with out:
                    json.dump(state, out)
                    out.flush()
                    os.fsync(out.fileno())
                os.replace(out.name, path)
            finally:
                Path(out.name).unlink(missing_ok=True)
        return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, type=Path)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("init").add_argument("plan", type=Path)
    commands.add_parser("status")
    claim = commands.add_parser("dispatch")
    claim.add_argument("--no-release", action="store_true", help="do not claim deployment tasks")
    for flag in ("limit", "budget"):
        claim.add_argument("--" + flag, type=int, help="temporarily reduce plan cap")
    for action in ("finish", "deploy", "confirm", "retry", "unsent"):
        sub = commands.add_parser(action)
        sub.add_argument("id")
        if action in ("deploy", "confirm"):
            for field in ("revision", "target", "deployment"):
                sub.add_argument("--" + field, required=True)
        if action in ("finish", "confirm"):
            sub.add_argument("--result", required=True, choices=("done", "failed"))
    args = parser.parse_args(argv)
    try:
        print(json.dumps(update(args), ensure_ascii=False))
    except (OSError, KeyError, TypeError, ValueError) as err:
        print(json.dumps({"error": str(err)}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
