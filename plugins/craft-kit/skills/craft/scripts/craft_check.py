#!/usr/bin/env python3
"""Standalone pre-flight check for the Antigravity Engineering Shop (craft-kit).

Verifies before handing a milestone back to client-kit:
  1. Tamper guard: docs/charter.md, docs/spec.md, pre-existing tests, and agent configs match baseline.
  2. app.json & package.json guard: valid schema, localhost-only HTTP, no deploy/provisioning or npx -y.
  3. Quality ratchets: Python complexity <= 10, new files <= 400 lines, no new silencers, no 6-line dups.
  4. Full test suite command from .handoff/app.json exits 0.
  5. With --mark-delivered (and clean git tree), advances .handoff/milestone.json state to `delivered`.
  6. With --orders-ready (and clean git tree), checks every .handoff/work-orders/*.json by the rules factory-kit
     applies, and advances the state to `orders-ready`. Only when .handoff/contractor.md offers a contractor.

Standard library only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import ast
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
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

HANDOFF_DIR = ".handoff"
MILESTONE_FILE = "milestone.json"
APP_FILE = "app.json"
RESEARCH_FILE = "research.md"
QUESTIONS_FILE = "questions.md"
CONTRACTOR_FILE = "contractor.md"
ORDERS_DIR = "work-orders"
CHARTER_PATH = "docs/charter.md"
SPEC_PATH = "docs/spec.md"

MAX_COMPLEXITY = 10
MAX_NEW_FILE_LINES = 400
DUP_WINDOW = 6
LOCAL_HOSTS = ("127.0.0.1", "localhost")
CODE_SUFFIXES = (".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx")
SKIP_DIRS = {".git", ".handoff", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next"}
PROTECTED_DIRS = (".claude", ".gemini", ".agents", ".git", ".factory")
PROTECTED_FILES = (".mcp.json", "claude.md", "claude.local.md", "gemini.md", "agents.md")

SILENCER_RES = (
    ("noqa", re.compile(r"#\s*noqa\b")),
    ("type-ignore", re.compile(r"#\s*type:\s*ignore\b")),
    ("bare-except", re.compile(r"^\s*except\s*:")),
    ("eslint-disable", re.compile(r"eslint-disable\b")),
    ("ts-ignore", re.compile(r"@ts-(?:ignore|expect-error)\b")),
)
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
ORDER_KINDS = ("build", "test", "fix", "review", "design")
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


def _py_cc(node: ast.AST) -> int:
    score = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.With, ast.AsyncWith, ast.IfExp)):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += max(0, len(child.values) - 1)
        elif isinstance(child, ast.comprehension):
            score += 1 + len(child.ifs)
    return score


def _complexities(src: str) -> Dict[str, int]:
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {}
    out: Dict[str, int] = {}

    class V(ast.NodeVisitor):
        def __init__(self) -> None:
            self.prefix: List[str] = []

        def visit_ClassDef(self, n: ast.ClassDef) -> None:
            self.prefix.append(n.name)
            self.generic_visit(n)
            self.prefix.pop()

        def visit_FunctionDef(self, n: ast.FunctionDef) -> None:
            out[".".join(self.prefix + [n.name])] = _py_cc(n)

        def visit_AsyncFunctionDef(self, n: ast.AsyncFunctionDef) -> None:
            out[".".join(self.prefix + [n.name])] = _py_cc(n)

    V().visit(tree)
    return out


def check_ratchets(repo: Path, base_head: str) -> List[str]:
    violations: List[str] = []
    changed = set(_git_changed(repo))
    if base_head:
        changed.update(ln.strip() for ln in _git(repo, "diff", "--name-only", base_head, "HEAD").stdout.splitlines() if ln.strip())
    code_changed = sorted(rel for rel in changed if rel.endswith(CODE_SUFFIXES))
    for rel in code_changed:
        p = repo / rel
        if not p.is_file() or p.is_symlink():
            continue
        src = p.read_text(encoding="utf-8", errors="replace")
        old_proc = _git(repo, "show", f"{base_head}:{rel}") if base_head else None
        old_src = old_proc.stdout if (old_proc and old_proc.returncode == 0) else None
        if old_src is None and len(src.splitlines()) > MAX_NEW_FILE_LINES:
            violations.append(f"file too large (new): {rel} has {len(src.splitlines())} lines (max {MAX_NEW_FILE_LINES})")
        if rel.endswith(".py"):
            old_cc = _complexities(old_src) if old_src else {}
            for fn, cc in sorted(_complexities(src).items()):
                if cc > MAX_COMPLEXITY and (fn not in old_cc or cc > old_cc[fn]):
                    violations.append(f"complexity > {MAX_COMPLEXITY}: {rel}:{fn} = {cc}")
    # Silencers in added lines
    diffs = [_git(repo, "diff", "-U0", "HEAD").stdout]
    if base_head:
        diffs.append(_git(repo, "diff", "-U0", base_head, "HEAD").stdout)
    added: Dict[str, List[str]] = defaultdict(list)
    for text in diffs:
        cur = ""
        for ln in text.splitlines():
            if ln.startswith("+++ b/"):
                cur = ln[6:].strip()
            elif ln.startswith("+") and not ln.startswith("+++") and cur:
                added[cur].append(ln[1:])
    for rel in _git(repo, "ls-files", "--others", "--exclude-standard").stdout.splitlines():
        rel = rel.strip()
        p = repo / rel
        if rel.endswith(CODE_SUFFIXES) and p.is_file() and not p.is_symlink():
            added[rel].extend(p.read_text(encoding="utf-8", errors="replace").splitlines())
    for rel, lines in sorted(added.items()):
        if not rel.endswith(CODE_SUFFIXES):
            continue
        for ln in lines:
            for label, rx in SILENCER_RES:
                if rx.search(ln):
                    violations.append(f"new silencer ({label}) in {rel}: {ln.strip()[:80]}")
                    break
    # Duplicate 6-line blocks touching changed files
    blocks: Dict[Tuple[str, ...], List[Tuple[str, int]]] = defaultdict(list)
    for root, dirs, names in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for fn in sorted(names):
            if not fn.endswith(CODE_SUFFIXES):
                continue
            full = Path(root) / fn
            rel = full.relative_to(repo).as_posix()
            normed = []
            for idx, ln in enumerate(full.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                s = ln.strip()
                if s and not s.startswith(("#", "//", "/*", "*")):
                    normed.append((idx, re.sub(r"\s+", " ", s)))
            for i in range(max(0, len(normed) - DUP_WINDOW + 1)):
                chunk = tuple(normed[j][1] for j in range(i, i + DUP_WINDOW))
                if sum(len(x) for x in chunk) >= 90:
                    blocks[chunk].append((rel, normed[i][0]))
    touched = set(code_changed)
    for locs in blocks.values():
        if len(locs) >= 2 and any(r in touched for r, _ in locs):
            violations.append(f"duplicate {DUP_WINDOW}-line block: {locs[0][0]}:{locs[0][1]} and {locs[1][0]}:{locs[1][1]}")
    return violations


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


def _check_each(folder: Path, names: List[str], tracked: Set[str]) -> Tuple[List[str], int]:
    """The problems of the order files, taken in name order, and how many are valid `design` orders."""
    problems: List[str] = []
    numbers: Set[str] = set()
    designs = 0
    for name in names:
        try:
            _require(ORDER_NAME.fullmatch(name), "the file name must be <nn>-<slug>.json")
            _require(name[:2] not in numbers, f"number {name[:2]} is used twice")
            numbers.add(name[:2])
            if _check_order(folder / name, tracked) == "design":
                designs += 1
                _require(designs == 1, "only one `design` order per batch")
        except (ValueError, RecursionError) as exc:
            problems.append(f"{name!r}: {exc}")
    return problems, designs


def _check_design_offer(repo: Path, designs: int) -> List[str]:
    offer = _read_own(repo / HANDOFF_DIR / CONTRACTOR_FILE, limit=MAX_OFFER_BYTES) or b""
    if not designs or b"`design`" in offer:
        return []
    return ["the offer takes no `design` order: launch the reviewer yourself"]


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
    found, designs = _check_each(folder, names, tracked)
    return problems + found + _check_design_offer(repo, designs)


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
    base_head = str(baseline.get("head") or "")

    problems: List[str] = []
    problems.extend(f"tamper: {x}" for x in check_tamper(repo, baseline))
    app, app_issues = check_app(repo)
    problems.extend(app_issues)
    problems.extend(f"ratchet: {x}" for x in check_ratchets(repo, base_head))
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
