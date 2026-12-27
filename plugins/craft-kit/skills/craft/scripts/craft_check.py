#!/usr/bin/env python3
"""Standalone pre-flight check for the Antigravity Engineering Shop (craft-kit).

Verifies before handing a milestone back to client-kit:
  1. Tamper guard: docs/charter.md, docs/spec.md, pre-existing tests, and agent configs match baseline.
  2. app.json & package.json guard: valid schema, localhost-only HTTP, no deploy/provisioning or npx -y.
  3. Code rules: new or worsened code must keep the limits `code_rules.py limits` prints; warnings never fail.
  4. Full test suite command from .handoff/app.json exits 0.
  5. With --mark-delivered (and clean git tree), advances .handoff/milestone.json state to `delivered`.
  6. With --orders-ready (and clean git tree), checks every .handoff/work-orders/*.json by the rules factory-kit
     applies, and advances the state to `orders-ready`. Only when .handoff/contractor.md offers a contractor.

Standard library only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import stat
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python3 -I` leaves the script's folder out

import code_rules

HANDOFF_DIR = ".handoff"
MILESTONE_FILE = "milestone.json"
APP_FILE = "app.json"
RESEARCH_FILE = "research.md"
QUESTIONS_FILE = "questions.md"
CONTRACTOR_FILE = "contractor.md"
ORDERS_DIR = "work-orders"
CHARTER_PATH = "docs/charter.md"
SPEC_PATH = "docs/spec.md"

LOCAL_HOSTS = ("127.0.0.1", "localhost")
PROTECTED_DIRS = (".claude", ".gemini", ".agents", ".git", ".factory")
PROTECTED_FILES = (".mcp.json", "claude.md", "claude.local.md", "gemini.md", "agents.md")

YES_SHORT = re.compile(r"^-[A-Za-z]*y[A-Za-z]*$")
NPM_CONFIG_YES = re.compile(r"(?:--npm[_-]config[_-]yes|npm_config_yes=)", re.I)
SHELL_C = re.compile(r"^-[A-Za-z]*c$")
ENV_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
CDK_WORDS = ("deploy", "bootstrap", "destroy")
DEPLOY_TOOLS: Dict[str, Optional[Tuple[str, ...]]] = {
    "cdk": CDK_WORDS, "aws-cdk": CDK_WORDS, "sam": ("deploy",), "terraform": ("apply", "destroy"),
    "tofu": ("apply", "destroy"), "pulumi": ("up", "destroy"), "serverless": ("deploy",),
    "sls": ("deploy",), "netlify": ("deploy",), "firebase": ("deploy",),
    "fly": ("deploy", "launch"), "flyctl": ("deploy", "launch"), "wrangler": ("deploy", "publish"),
    "railway": ("up",), "heroku": None, "gcloud": None, "az": None, "aws": None, "stripe": None,
    "kubectl": ("apply", "create"), "helm": ("install", "upgrade"), "docker": ("push",),
}
TOOL_ALIASES = {"firebase-tools": "firebase", "netlify-cli": "netlify", "ntl": "netlify", "@railway/cli": "railway"}
VERCEL_SAFE = ("dev", "build")
SHELLS = ("sh", "bash", "zsh", "dash")
WRAPPERS = ("env", "sudo", "time", "nohup", "command", "exec", "nice")
SEPARATOR_CHARS = set(";&|()")

# Work orders: the same limits as factory-kit's work_orders.py, which has the last word.
ORDER_KINDS = ("build", "test", "test-first", "fix", "review", "design")
NEWER_KINDS = {"design": "launch the reviewer yourself", "test-first": "write those tests yourself"}
READ_ONLY = ("review", "design")
MAX_OFFER_BYTES = 64 * 1024
ORDER_KEYS = {"version", "kind", "title", "goal", "allow", "read", "proof"}
ORDER_NAME = re.compile(r"[0-9]{2}-[a-z0-9]+(-[a-z0-9]+)*\.json")
MAX_ORDERS, MAX_ORDER_BYTES, MAX_ORDER_PATHS = 8, 64 * 1024, 20
MAX_ORDER_TITLE, MAX_ORDER_GOAL = 120, 8000
PROOF_OPERATORS = {"&&", "||", ";", "|"}


def _read_own(path: Path, limit: Optional[int] = None) -> Optional[bytes]:
    """Read a regular file without following symlinks or blocking on FIFO pipes."""
    try:
        fd = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return None
        chunks: List[bytes] = []
        left = limit
        while left is None or left > 0:
            chunk = os.read(fd, 1 << 20 if left is None else min(left, 1 << 20))
            if not chunk:
                break
            chunks.append(chunk)
            left = None if left is None else left - len(chunk)
        return b"".join(chunks)
    except OSError:
        return None
    finally:
        os.close(fd)


def _write_own(path: Path, text: str, mode: int = 0o600) -> None:
    """Write atomically via a random temp filename; refuse symlink parent directory."""
    if path.parent.is_symlink():
        raise ValueError(f"refusing to write through symlink directory: {path.parent}")
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh:
            os.fchmod(fh.fileno(), mode)
            fh.write(text.encode("utf-8"))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_protected(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    segs = [s.lower() for s in norm.split("/") if s and s != "."]
    for i, seg in enumerate(segs):
        if seg in PROTECTED_DIRS:
            return True
        if i == len(segs) - 1 and seg in PROTECTED_FILES:
            return True
    return False


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True, check=False)


def _git_changed(repo: Path) -> List[str]:
    tracked = [p for p in _git(repo, "diff", "--name-only", "-z", "HEAD").stdout.split("\0") if p]
    untracked = [p for p in _git(repo, "ls-files", "--others", "--exclude-standard", "-z").stdout.split("\0") if p]
    return sorted(set(tracked) | set(untracked))


def _npx_auto_yes(cmd: str) -> bool:
    if NPM_CONFIG_YES.search(cmd):
        return True
    try:
        words = shlex.split(cmd)
    except ValueError:
        return False
    for i, w in enumerate(words):
        if w == "npx" or (w == "npm" and i + 1 < len(words) and words[i + 1] in ("exec", "x")):
            if any(x == "--yes" or YES_SHORT.match(x) for x in words[i + 1:]):
                return True
    return False


def _parts(cmd: str) -> List[List[str]]:
    lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    try:
        tokens = list(lex)
    except ValueError:
        tokens = re.split(r"\s+", cmd.replace("\n", " ; ").strip())
    out: List[List[str]] = [[]]
    for tok in tokens:
        if tok and set(tok) <= SEPARATOR_CHARS:
            out.append([])
        else:
            out[-1].append(tok)
    return [p for p in out if p]


def _deploy_part(words: List[str]) -> bool:
    while words and (ENV_ASSIGN.match(words[0]) or os.path.basename(words[0]) in WRAPPERS):
        words = words[1:]
        while words and words[0].startswith("-"):
            words = words[1:]
    if not words:
        return False
    if "cdk" in words and any(w in CDK_WORDS for w in words[words.index("cdk") + 1:]):
        return True
    name, rest = os.path.basename(words[0]), words[1:]
    if name in SHELLS:
        for i, w in enumerate(rest[:-1]):
            if SHELL_C.match(w):
                return _is_deploy(rest[i + 1])
    if name in ("npx", "bunx"):
        return _deploy_part([w for w in rest if not w.startswith("-")])
    if name == "npm" and "publish" in rest[:2]:
        return True
    base = TOOL_ALIASES.get(name.split("@")[0], name.split("@")[0])
    if base == "vercel":
        sub = next((x for x in rest if not x.startswith("-")), None)
        return sub not in VERCEL_SAFE
    if base in DEPLOY_TOOLS:
        subs = DEPLOY_TOOLS[base]
        return subs is None or any(x in subs for x in rest)
    return False


def _is_deploy(cmd: str) -> bool:
    return any(_deploy_part(p) for p in _parts(cmd))


def check_tamper(repo: Path, baseline: Dict[str, object]) -> List[str]:
    violations: List[str] = []
    base_files = baseline.get("files") if isinstance(baseline, dict) else {}
    if isinstance(base_files, dict):
        for rel, expected in sorted(base_files.items()):
            p = repo / rel
            if not p.is_file() or p.is_symlink():
                violations.append(f"deleted or replaced baseline file: {rel}")
            elif _sha256(p) != expected:
                kind = "contract doc" if rel in (CHARTER_PATH, SPEC_PATH) else "pre-existing test"
                violations.append(f"modified {kind}: {rel}")
    base_prot = baseline.get("protected") if isinstance(baseline, dict) else {}
    if not isinstance(base_prot, dict):
        base_prot = {}
    cur_prot: Dict[str, str] = {}
    for root, dirs, names in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in (".git", ".handoff", "node_modules", "__pycache__", ".venv", "venv"))
        for fn in sorted(names):
            full = Path(root) / fn
            if not full.is_file() and not full.is_symlink():
                continue
            rel = full.relative_to(repo).as_posix()
            if _is_protected(rel):
                cur_prot[rel] = "symlink" if full.is_symlink() else _sha256(full)
    for rel in sorted(set(base_prot) | set(cur_prot)):
        if rel not in base_prot:
            violations.append(f"added protected agent config: {rel}")
        elif rel not in cur_prot:
            violations.append(f"deleted protected agent config: {rel}")
        elif base_prot[rel] != cur_prot[rel]:
            violations.append(f"modified protected agent config: {rel}")
    return violations


def check_app(repo: Path) -> Tuple[Optional[dict], List[str]]:
    path = repo / HANDOFF_DIR / APP_FILE
    if not os.path.lexists(path):
        return None, [f"missing {HANDOFF_DIR}/{APP_FILE}"]
    raw = _read_own(path, limit=1 << 20)
    if raw is None:
        return None, [f"{APP_FILE} must be a regular file (not a symlink or pipe)"]
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        return None, [f"invalid {APP_FILE}: {exc}"]
    if not isinstance(data, dict) or data.get("kind") not in ("cli", "http"):
        return None, ['app.json: "kind" must be "cli" or "http"']
    issues: List[str] = []
    for key in ("cli", "build", "start", "suite"):
        val = data.get(key, "")
        if not isinstance(val, str):
            issues.append(f'app.json: "{key}" must be a string')
            continue
        if val and _is_deploy(val):
            issues.append(f'app.json: "{key}" must not deploy or provision')
        if val and _npx_auto_yes(val):
            issues.append(f'app.json: "{key}" must not use npx -y/--yes')
    if data["kind"] == "cli" and not str(data.get("cli", "")).strip():
        issues.append('app.json: kind "cli" requires "cli"')
    if data["kind"] == "http":
        parsed = urlparse(str(data.get("url", "")))
        try:
            port = parsed.port
        except ValueError:
            port = None
        if not str(data.get("start", "")).strip() or parsed.hostname not in LOCAL_HOSTS or not port:
            issues.append('app.json: kind "http" requires "start" and localhost/127.0.0.1 "url" with port')
    return data, issues


def check_ratchets(repo: Path, cur: Dict[str, object]) -> List[str]:
    """Return what the code rules block since the milestone's first handoff, and print their warnings."""
    baseline = cur.get("baseline")
    head = baseline.get("head") if isinstance(baseline, dict) else ""
    listed = cur.get("quality_exceptions")
    allowed = [x for x in listed if isinstance(x, dict)] if isinstance(listed, list) else []
    try:
        report = code_rules.check_repo(repo, str(cur.get("quality_base") or head or ""), allowed)
    except code_rules.RulesError as exc:
        return [f"code rules cannot run: {exc}"]
    for finding in report.warnings:
        print(f"  warning: {finding.text()}")
    return [finding.text() for finding in report.blocking]


def _notice_checker(data: Dict[str, object]) -> None:
    """Say when factory-kit judges with other code rules than these. It fails nothing."""
    theirs = data.get("code_rules_sha")
    if theirs and theirs != code_rules.checker_sha():
        print("notice: update craft-kit, its code rules differ from factory-kit's")


def run_suite(repo: Path, cmd: str) -> List[str]:
    if not cmd:
        return []
    env = dict(os.environ, npm_config_yes="false", PYTHONDONTWRITEBYTECODE="1")
    try:
        proc = subprocess.run(shlex.split(cmd), cwd=str(repo), env=env, capture_output=True, text=True, timeout=300, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        return [f"suite failed to run: {exc}"]
    if proc.returncode == 0:
        return []
    lines = [ln for ln in (proc.stdout + "\n" + proc.stderr).splitlines() if ln.strip()][-15:]
    return lines or [f"suite exited {proc.returncode}"]


def _require_nonempty_handoff(repo: Path, filename: str) -> Optional[str]:
    path = repo / HANDOFF_DIR / filename
    if not os.path.lexists(path):
        return f"missing {HANDOFF_DIR}/{filename}"
    raw = _read_own(path, limit=4 << 20)
    if raw is None:
        return f"{HANDOFF_DIR}/{filename} must be a regular file (not a symlink or pipe)"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return f"invalid UTF-8 in {HANDOFF_DIR}/{filename}: {exc}"
    if not text.strip():
        return f"{HANDOFF_DIR}/{filename} must not be empty"
    return None


def _handle_research_done(repo: Path, mpath: Path, data: dict, cur: dict, baseline: Dict[str, object]) -> int:
    if cur.get("state") != "research":
        print(f"craft_check {cur['id']}: FAIL\n  - state must be 'research' for --mark-research-done (got {cur.get('state')!r})")
        return 1
    problems: List[str] = []
    if baseline:
        problems.extend(f"tamper: {x}" for x in check_tamper(repo, baseline))
    err = _require_nonempty_handoff(repo, RESEARCH_FILE)
    if err:
        problems.append(err)
    if problems:
        print(f"craft_check {cur['id']}: FAIL")
        for line in problems:
            print(f"  - {line}")
        return 1
    cur["state"] = "research-done"
    _write_own(mpath, json.dumps(data, indent=2) + "\n")
    print(f"craft_check {cur['id']}: PASS (marked research-done)")
    return 0


def _handle_ask_clarification(repo: Path, mpath: Path, data: dict, cur: dict, baseline: Dict[str, object]) -> int:
    allowed = ("ready-for-engineering", "ready-for-shop", "rejected", "research", "orders-done")
    if cur.get("state") not in allowed:
        print(f"craft_check {cur['id']}: FAIL\n  - state must be one of {allowed} for --ask-clarification (got {cur.get('state')!r})")
        return 1
    problems: List[str] = []
    if baseline:
        problems.extend(f"tamper: {x}" for x in check_tamper(repo, baseline))
    err = _require_nonempty_handoff(repo, QUESTIONS_FILE)
    if err:
        problems.append(err)
    if problems:
        print(f"craft_check {cur['id']}: FAIL")
        for line in problems:
            print(f"  - {line}")
        return 1
    cur["state"] = "needs-clarification"
    _write_own(mpath, json.dumps(data, indent=2) + "\n")
    print(f"craft_check {cur['id']}: PASS (marked needs-clarification)")
    return 0


def _require(ok: object, why: str) -> None:
    if not ok:
        raise ValueError(why)


def _has_control(text: str, keep: str = "") -> bool:
    return any(c not in keep and unicodedata.category(c) in ("Cc", "Cs") for c in text)


def _check_order_text(order: dict, key: str, limit: int, keep: str = "") -> None:
    value = order[key]
    ok = isinstance(value, str) and value.strip() and len(value) <= limit and not _has_control(value, keep)
    _require(ok, f'"{key}" must be {"text" if keep else "one line"}, 1 to {limit} characters')


def _check_order_paths(order: dict, key: str, low: int, high: int) -> None:
    value = order[key]
    ok = isinstance(value, list) and low <= len(value) <= high and all(isinstance(x, str) for x in value)
    _require(ok, f'"{key}" must be a list of {low} to {high} paths')


def _check_allow(entry: str) -> None:
    base = entry[:-3] if entry.endswith("/**") else entry
    plain = not _has_control(base) and not set(base) & set("*?[\\~") and ".." not in base
    ok = plain and all(part not in ("", ".") for part in base.split("/"))
    _require(ok, f'"allow" entry {entry!r} must be an exact relative file or a folder ending in /**')


def _check_proof(proof: object) -> None:
    ok = isinstance(proof, str) and proof.strip() and not _has_control(proof, "\t")
    _require(ok, '"proof" must be one command on one line')
    _require(not PROOF_OPERATORS & set(shlex.split(proof)), '"proof" must be one command, without && || ; |')
    _require(not _is_deploy(proof), '"proof" must not deploy, provision, or publish')
    _require(not _npx_auto_yes(proof), '"proof" must not use npx -y/--yes')


def _check_order(path: Path, tracked: Set[str]) -> str:
    """Return the order's kind, or raise ValueError with the first rule this order file breaks."""
    raw = _read_own(path, limit=MAX_ORDER_BYTES + 1)
    _require(raw is not None, "must be a regular file")
    _require(len(raw) <= MAX_ORDER_BYTES, f"is larger than {MAX_ORDER_BYTES // 1024} KB")
    order = json.loads(raw.decode("utf-8"))
    _require(isinstance(order, dict) and set(order) == ORDER_KEYS,
             "needs exactly the keys " + ", ".join(sorted(ORDER_KEYS)))
    _require(type(order["version"]) is int and order["version"] == 1, '"version" must be 1')
    _require(order["kind"] in ORDER_KINDS, '"kind" must be one of ' + ", ".join(ORDER_KINDS))
    read_only = order["kind"] in READ_ONLY
    _check_order_text(order, "title", MAX_ORDER_TITLE)
    _check_order_text(order, "goal", MAX_ORDER_GOAL, "\t\n\r")
    _check_order_paths(order, "allow", 0 if read_only else 1, 0 if read_only else MAX_ORDER_PATHS)
    _check_order_paths(order, "read", 1 if read_only else 0, MAX_ORDER_PATHS)
    for entry in order["allow"]:
        _check_allow(entry)
    unknown = [p for p in order["read"] if p not in tracked]
    _require(not unknown, '"read" names files git does not track: ' + ", ".join(map(repr, unknown)))
    if read_only:
        _require(order["proof"] == "", f'a {order["kind"]} order needs "proof": ""')
    else:
        _check_proof(order["proof"])
    return order["kind"]


def _check_each(folder: Path, names: List[str], tracked: Set[str]) -> Tuple[List[str], Set[str]]:
    """The problems of the order files, taken in name order, and the kinds of the valid ones."""
    problems: List[str] = []
    numbers, kinds = set(), set()
    for name in names:
        try:
            _require(ORDER_NAME.fullmatch(name), "the file name must be <nn>-<slug>.json")
            _require(name[:2] not in numbers, f"number {name[:2]} is used twice")
            numbers.add(name[:2])
            kind = _check_order(folder / name, tracked)
            _require(kind != "design" or kind not in kinds, "only one `design` order per batch")
            kinds.add(kind)
        except (ValueError, RecursionError) as exc:
            problems.append(f"{name!r}: {exc}")
    return problems, kinds


def _check_offer(repo: Path, kinds: Set[str]) -> List[str]:
    offer = _read_own(repo / HANDOFF_DIR / CONTRACTOR_FILE, limit=MAX_OFFER_BYTES) or b""
    return [f"the offer takes no `{kind}` order: {instead}" for kind, instead in NEWER_KINDS.items()
            if kind in kinds and f"`{kind}`".encode() not in offer]


def check_orders(repo: Path) -> List[str]:
    folder = repo / HANDOFF_DIR / ORDERS_DIR
    where = f"{HANDOFF_DIR}/{ORDERS_DIR}"
    if folder.is_symlink() or folder.parent.is_symlink():
        return [f"{where} must not be a link"]
    names = sorted(n for n in os.listdir(folder) if n.endswith(".json")) if folder.is_dir() else []
    if not names:
        return [f"no work order in {where}/"]
    problems = [] if len(names) <= MAX_ORDERS else [f"{len(names)} work orders: at most {MAX_ORDERS} at once"]
    tracked = {p for p in _git(repo, "ls-files", "-z").stdout.split("\0") if p}
    found, kinds = _check_each(folder, names, tracked)
    return problems + found + _check_offer(repo, kinds)


def _handle_orders_ready(repo: Path, mpath: Path, data: dict, cur: dict, baseline: Dict[str, object]) -> int:
    allowed = ("ready-for-engineering", "ready-for-shop", "rejected", "orders-done")
    problems: List[str] = []
    if cur.get("state") not in allowed:
        problems.append(f"state must be one of {allowed} for --orders-ready (got {cur.get('state')!r})")
    elif _read_own(repo / HANDOFF_DIR / CONTRACTOR_FILE, limit=1) is None:
        problems.append("no contractor is offered: do the work yourself")
    else:
        problems.extend(f"tamper: {x}" for x in check_tamper(repo, baseline))
        problems.extend(f"order: {x}" for x in check_orders(repo))
        dirty = _git_changed(repo)
        if dirty:
            problems.append(f"commit all changes before --orders-ready ({', '.join(dirty[:5])})")
    if problems:
        print(f"craft_check {cur['id']}: FAIL")
        for line in problems:
            print(f"  - {line}")
        return 1
    cur["state"] = "orders-ready"
    _write_own(mpath, json.dumps(data, indent=2) + "\n")
    print(f"craft_check {cur['id']}: PASS (marked orders-ready). End your turn now: factory-kit runs the orders.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="craft_check.py", description="Pre-flight check for craft-kit deliveries")
    p.add_argument("repo")
    grp = p.add_mutually_exclusive_group()
    grp.add_argument("--mark-delivered", action="store_true")
    grp.add_argument("--mark-research-done", action="store_true")
    grp.add_argument("--ask-clarification", action="store_true")
    grp.add_argument("--orders-ready", action="store_true")
    p.add_argument("--skip-suite", action="store_true")
    a = p.parse_args(argv)

    repo = Path(a.repo).resolve()
    mpath = repo / HANDOFF_DIR / MILESTONE_FILE
    if not os.path.lexists(mpath):
        print(f"craft_check: missing {mpath}", file=sys.stderr)
        return 2
    mraw = _read_own(mpath, limit=4 << 20)
    if mraw is None:
        print(f"craft_check: {mpath} must be a regular file (not a symlink or pipe)", file=sys.stderr)
        return 2
    data = json.loads(mraw.decode("utf-8"))
    cur = next((m for m in data.get("milestones", []) if m.get("state") != "accepted"), None)
    if cur is None:
        print("craft_check: all milestones accepted")
        return 0
    baseline = cur.get("baseline") if isinstance(cur.get("baseline"), dict) else {}
    if a.mark_research_done:
        return _handle_research_done(repo, mpath, data, cur, baseline)
    if a.ask_clarification:
        return _handle_ask_clarification(repo, mpath, data, cur, baseline)
    if a.orders_ready:
        return _handle_orders_ready(repo, mpath, data, cur, baseline)
    _notice_checker(data)

    problems: List[str] = []
    problems.extend(f"tamper: {x}" for x in check_tamper(repo, baseline))
    app, app_issues = check_app(repo)
    problems.extend(app_issues)
    problems.extend(f"ratchet: {x}" for x in check_ratchets(repo, cur))
    if not a.skip_suite and app is not None and app.get("suite"):
        problems.extend(f"suite: {x}" for x in run_suite(repo, str(app["suite"])))

    if problems:
        print(f"craft_check {cur['id']}: FAIL")
        for line in problems:
            print(f"  - {line}")
        return 1

    if a.mark_delivered:
        dirty = _git_changed(repo)
        if dirty:
            print(f"craft_check: commit all changes before --mark-delivered ({', '.join(dirty[:5])})", file=sys.stderr)
            return 1
        cur["state"] = "delivered"
        _write_own(mpath, json.dumps(data, indent=2) + "\n")
        print(f"craft_check {cur['id']}: PASS (marked delivered)")
    else:
        print(f"craft_check {cur['id']}: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
