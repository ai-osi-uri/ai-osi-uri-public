"""Reuse local verification evidence, never publish or restore files.

--offline is the caller's assertion of a trusted, deterministic, local check,
not a network sandbox. Do not use for deployment, external services, real user
flows or non-repeatable commands. Specify every external input in --context
(toolchain, target SDK, installed dependency state, build flags and Git revision
if applicable). Missing information means omit --offline. Use a private store
outside this checkout. No command text, environment or child output is cached.
"""
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time


CHECKS = ("unit", "typecheck", "lint", "build")
MAX_AGE = 86400


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _content(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _tree(root, outputs):
    """Hash the whole checkout, including untracked inputs and hidden config.
    Split generated outputs from inputs so a build can change just its outputs.
    """
    inputs, generated = [], []
    # A first build may create parent folders of a declared nested artifact.
    # Their metadata belongs to the output. Other children are still inputs.
    parents = {d for p in outputs for d in p.parents if d != root and d.is_relative_to(root)}

    def visit(path, output=False):
        output = output or path in outputs
        items = generated if output else inputs
        mode = path.lstat().st_mode
        rel = str(path.relative_to(root))
        if stat.S_ISDIR(mode):
            (generated if path in parents else items).append((rel, mode))
            for child in sorted(path.iterdir()):
                if child.name != ".git":
                    visit(child, output)
        elif stat.S_ISREG(mode):
            items.append((rel, mode, _content(path)))
        elif stat.S_ISLNK(mode) and not output:
            target = path.resolve(strict=True)
            if not target.is_relative_to(root) or ".git" in target.relative_to(root).parts:
                raise ValueError("untracked link")
            # In-tree target content is hashed during the regular traversal.
            items.append((rel, mode, os.readlink(path)))
        else:
            raise ValueError("unsupported file type")

    visit(root)
    # An output has to contain a file. Empty or absent directories are not evidence.
    if outputs and not _complete(root, outputs):
        return _digest(inputs), None
    return _digest(inputs), _digest(generated)


def _complete(root, outputs):
    for path in outputs:
        if path.resolve() != path or not path.is_relative_to(root):
            return False
        if not path.is_file() and not (path.is_dir() and any(
                f.is_file() and not f.is_symlink() for f in path.rglob("*"))):
            return False
    return True


def _snapshot(root, outputs, command, context):
    exe = shutil.which(command[0], path=os.environ.get("PATH"))
    if not exe:
        raise ValueError("executable not resolved")
    binary = (root / exe).resolve(strict=True)
    source, artifacts = _tree(root, outputs)
    identity = [source, context, sys.version, platform.platform(), platform.machine(),
                str(binary), _content(binary), dict(os.environ)]
    return _digest(identity), artifacts


def _entry(root, store, check, command, paths):
    if store == root or store.is_relative_to(root):
        raise ValueError("cache inside project")
    store.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = store.stat()
    if hasattr(os, "getuid") and (info.st_uid != os.getuid() or info.st_mode & 0o077):
        raise ValueError("not a private store")
    key = _digest(["app-check-v1", str(root), check, command, paths])
    return store / (key + ".json")


def _lock(stack, entry):
    # A second coordinator cannot race a fresh/failed rerun on the same evidence.
    # The kernel releases the lock on process exit, including interruption.
    lock = stack.enter_context(entry.with_suffix(".lock").open("a+b"))
    if os.name == "nt":
        import msvcrt
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _matches(entry, snapshot):
    try:
        record = json.loads(entry.read_bytes())
        return (snapshot[1] is not None and record["stamp"] == _digest(snapshot)
                and 0 <= time.time() - record["time"] < MAX_AGE)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def _write(entry, snapshot):
    with tempfile.NamedTemporaryFile("w", dir=entry.parent, delete=False) as f:
        json.dump({"stamp": _digest(snapshot), "time": time.time()}, f)
    try:
        os.replace(f.name, entry)
    finally:
        Path(f.name).unlink(missing_ok=True)


def run_check(command, *, root, store, check, context="", offline=False, fresh=False,
              high_risk=False, outputs=()):
    """Run one argv without a shell. Return only aggregate verification evidence."""
    if check not in CHECKS or not command:
        raise ValueError("expected a local check and a command")
    start = time.monotonic()

    def result(rc, state, reason):
        return dict(event="check", check=check, cache=state, reason=reason,
                    exit_code=rc, duration_ms=round((time.monotonic() - start) * 1000))

    root = Path(root).resolve(strict=True)
    command = [os.fspath(arg) for arg in command]
    paths = sorted(os.fspath(p) for p in outputs)
    artifact_paths = {root / p for p in paths}
    if any(Path(p).is_absolute() or not Path(p).parts or
           set(Path(p).parts) & {"..", ".git"} for p in paths):
        return result(2, "bypass", "invalid_outputs")
    if not offline:
        reason = "not_offline"
    elif high_risk or fresh:
        reason = "high_risk" if high_risk else "fresh"
    elif not context.strip() or re.search(r"unknown|未確認|不明|未指定|未設定|[?]|^(?:none|null|なし|n/a|-)$",
                                          context.strip(), re.I):
        reason = "missing_context"
    elif check == "build" and not paths:
        reason = "missing_outputs"
    else:
        reason = ""
    with ExitStack() as stack:
        try:
            entry = _entry(root, Path(store).resolve(), check, command, paths)
        except (OSError, RuntimeError, ValueError):
            reason = "unverifiable"
        else:
            try:
                _lock(stack, entry)
            except OSError:
                return result(75, "bypass", "store_busy")
            if not reason:
                try:
                    before = _snapshot(root, artifact_paths, command, context)
                    if _matches(entry, before):
                        return result(0, "hit", "verified")
                except (OSError, RuntimeError, ValueError):
                    reason = "unverifiable"
            # Even a failed forced rerun invalidates any previous pass.
            try:
                entry.unlink(missing_ok=True)
            except OSError:
                return result(75, "bypass", "store_unavailable")

        try:
            rc = subprocess.run(command, cwd=root, check=False).returncode
        except OSError:
            return result(127, "bypass", "launch_failed")
        if rc:
            return result(rc, "bypass" if reason else "miss", "failed")
        try:
            if not _complete(root, artifact_paths):
                return result(1, "bypass", "missing_artifacts")
        except (OSError, RuntimeError, ValueError):
            return result(1, "bypass", "invalid_artifacts")
        if reason:
            return result(0, "bypass", reason)
        try:
            after = _snapshot(root, artifact_paths, command, context)
            if before[0] != after[0] or after[1] is None:
                return result(0, "bypass", "unstable")
            _write(entry, after)
            return result(0, "miss", "recorded")
        except (OSError, RuntimeError, ValueError):
            return result(0, "bypass", "unverifiable")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=("run",))
    parser.add_argument("--root", required=True)
    parser.add_argument("--store", required=True)
    parser.add_argument("--check", required=True, choices=CHECKS)
    parser.add_argument("--context", default="")
    parser.add_argument("--output", dest="outputs", action="append", default=[])
    for flag in ("--offline", "--fresh", "--high-risk"):
        parser.add_argument(flag, action="store_true")
    args = list(sys.argv[1:] if argv is None else argv)
    if "--" not in args or args.index("--") == len(args) - 1:
        if "-h" in args or "--help" in args:
            parser.print_help()
            parser.exit()
        parser.error("append -- followed by executable and arguments")
    cut = args.index("--")
    parsed = parser.parse_args(args[:cut])
    del parsed.action
    parsed.command = args[cut + 1:]
    return parsed


if __name__ == "__main__":
    event = run_check(**vars(parse_args()))
    print(json.dumps(event), file=sys.stderr)
    sys.exit(event["exit_code"])
