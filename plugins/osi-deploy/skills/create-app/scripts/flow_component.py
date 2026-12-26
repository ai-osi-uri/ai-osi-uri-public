"""Preview and pin an approved local component in one application. No fetch or execution."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("regular local file required")
    return path.read_bytes()


def replace(path, data):
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        name = Path(temp.name)
        try:
            temp.write(data)
            temp.close()
            name.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
            os.replace(name, path)
        finally:
            name.unlink(missing_ok=True)


def locations(args):
    root = args.root.resolve(strict=True)
    if not root.is_dir() or root == root.parent:
        raise ValueError("expected an application directory")
    target = root
    for part in args.target.split("/"):
        if not part or part.startswith(".") or "\\" in part or ":" in part:
            raise ValueError("use a relative, non-hidden target inside the application")
        target /= part
        if target.is_symlink():
            raise ValueError("target cannot traverse a symlink")
    store = root / ".app-components"
    manifest = store / (digest(args.target.encode()) + ".json")
    if store.is_symlink() or manifest.is_symlink():
        raise ValueError("symlink in component store")
    return target, store, manifest


def operate(args):
    target, store, manifest = locations(args)
    if args.action in ("preview", "status"):
        return check(args, target, store, manifest)
    store.mkdir(exist_ok=True)
    lock = store / "updating"
    lock.mkdir()  # Serialize all writers, including those with differently cased paths.
    try:
        return check(args, target, store, manifest)
    finally:
        lock.rmdir()


def check(args, target, store, manifest):
    state = {"target": args.target, "history": [], "pins": {}}
    if manifest.exists():
        state = json.loads(regular(manifest))
        if state["target"] != args.target or not state["history"]:
            raise ValueError("component record mismatch")
    history, pins = state["history"], state["pins"]
    if not isinstance(history, list) or not isinstance(pins, dict):
        raise ValueError("invalid component history")
    for entry in history:
        key = ("local/" if entry["override"] else "shared/") + entry["version"]
        if (type(entry["override"]) is not bool or not re.fullmatch("[0-9a-f]{64}", entry["pin"])
                or pins.get(key) != entry["pin"]):
            raise ValueError("invalid version record")
    current = history[-1] if history else None
    old = regular(target) if target.exists() else None
    base = digest(old) if old is not None else "absent"
    if current and current["pin"] != base:
        raise ValueError("local edits or missing file: reconcile before changing versions")
    if args.action == "status":
        return {"target": args.target, "current": current, "pin": base,
                "previous": history[-2] if len(history) > 1 else None}
    if args.action == "rollback":
        if not current or base != args.pin or len(history) < 2:
            raise ValueError("check the current pin and previous version")
        history.pop()
        item = history[-1]
        pin = item["pin"]
        data = regular(store / (pin + ".blob"))
        if digest(data) != pin:
            raise ValueError("snapshot mismatch")
    else:
        if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9._+-]{0,99}", args.version):
            raise ValueError("invalid version")
        data = regular(args.source)
        pin = digest(data)
        item = {"version": args.version, "pin": pin, "override": args.override}
        key = ("local/" if args.override else "shared/") + args.version
        if pins.setdefault(key, pin) != pin:
            raise ValueError("version already pinned to other bytes")
        if not current and old is not None and old != data:
            raise ValueError("unmanaged target: register existing bytes first")
        if current and current["override"] and not (args.override or args.resume_shared):
            raise ValueError("application override pinned: use --resume-shared to switch")
        if current and regular(store / (base + ".blob")) != old:
            raise ValueError("restore the current snapshot before upgrading")
        if args.action == "preview":
            return {"target": args.target, "current": current, "base": base,
                    "bytes": len(data), "changed": current != item, **item}
        if args.pin != pin or args.base != base:
            raise ValueError("source or target changed: preview again")
        if item == current:
            return {"target": args.target, "changed": False, **item}
        snapshot = store / (pin + ".blob")
        if snapshot.is_symlink() or snapshot.exists():
            if regular(snapshot) != data:
                raise ValueError("snapshot mismatch")
        else:
            replace(snapshot, data)
        history.append(item)

    # Never follow a changed target while finishing an update.
    if locations(args) != (target, store, manifest) or (regular(target) if target.exists() else None) != old:
        raise ValueError("target changed during update")
    target.parent.mkdir(parents=True, exist_ok=True)
    if old != data:
        replace(target, data)
    try:
        replace(manifest, (json.dumps(state, indent=2) + "\n").encode())
    except OSError:
        if old != data and regular(target) == data:
            if old is None:
                target.unlink()
            else:
                replace(target, old)
        raise
    return {"target": args.target, "changed": True, **item}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("preview", "adopt", "status", "rollback"):
        p = actions.add_parser(action)
        p.add_argument("--root", required=True, type=Path)
        p.add_argument("--target", required=True)
        if action in ("preview", "adopt"):
            p.add_argument("--source", required=True, type=Path)
            p.add_argument("--version", required=True)
            mode = p.add_mutually_exclusive_group()
            mode.add_argument("--override", action="store_true")
            mode.add_argument("--resume-shared", action="store_true")
        if action in ("adopt", "rollback"):
            p.add_argument("--pin", required=True)
        if action == "adopt":
            p.add_argument("--base", default="absent")
    try:
        print(json.dumps(operate(parser.parse_args(argv))))
        return 0
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
