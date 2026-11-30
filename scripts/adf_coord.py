#!/usr/bin/env python3
"""ADF agent coordination: reservations, activity log, handover validation, resume check. Stdlib only.

State lives in --state (default <repo>/.adf-state, git-ignored). Task ids are opaque strings and
`source` is free text, so any task provider (Trello later, files, issues) can feed it; no provider
integration is implemented.

Commands:
  reserve --task T --owner O [--branch B] [--worktree W] [--paths P ...] [--ttl SECONDS] [--source S]
  renew --task T --owner O [--ttl SECONDS]
  release --task T --owner O
  recover --task T --by O          take over an EXPIRED reservation (logged)
  list
  log --task T --agent A --status S [--repo R --branch B --commit C --tests X --review Y --note N]
  validate-handover FILE
  resume-check --handover FILE --repo DIR [--run CMD]
Exit codes: 0 ok, 1 invalid/mismatch, 2 conflict.
"""
import argparse, fcntl, json, os, posixpath, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TTL = 4 * 3600
STATUSES = ("in progress", "implemented", "reviewed", "merged", "deployed")
HANDOVER_FIELDS = ["Task ID / reservation owner", "Repository / branch / commit", "Working tree status",
                   "Scope and acceptance criteria", "Changes and decisions", "Commands and actual results",
                   "Independent review evidence", "Blockers and next action", "Usage metrics", "Status"]
SECRET_PATTERNS = [re.compile(p) for p in (
    r"AKIA[0-9A-Z]{16}", r"ghp_[A-Za-z0-9]{20,}", r"xox[bap]-[A-Za-z0-9-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----", r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{16,}",
    r"github_pat_[A-Za-z0-9_]{20,}", r"glpat-[A-Za-z0-9_-]{16,}", r"sk-[A-Za-z0-9_-]{16,}",
    r"(?i)(?<![A-Za-z])(password|passwd|secret|secret_access_key|token|api[_-]?key)\s*[=:]\s*\S{6,}")]
NO_RESULTS = re.compile(r"(?i)^\W*(none|n\.?/?a\.?|nothing|pending|tbd|not (yet )?(run|performed|done|started)|unavailable|-)?\W*$")
EVIDENCE_RE = re.compile(r"^reviewer=(?P<reviewer>\S+)\s+session=(?P<session>\S+)\s+record=(?P<record>\S+)$")


def redact(s):
    for p in SECRET_PATTERNS:
        s = p.sub("[REDACTED]", s)
    return s


class Store:
    def __init__(self, state=None, now=time.time):
        self.dir = Path(state) if state else ROOT / ".adf-state"
        self.res = self.dir / "reservations"
        self.res.mkdir(parents=True, exist_ok=True)
        self.now = now
        self.logf = self.dir / "activity.jsonl"

    def _lock(self):
        f = open(self.dir / ".lock", "a")
        fcntl.flock(f, fcntl.LOCK_EX)
        return f

    def _path(self, task):
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", task) or task.startswith("."):
            raise ValueError(f"invalid task id: {task!r}")
        return self.res / f"{task}.json"

    def _all(self):
        out = {}
        for p in self.res.glob("*.json"):
            try:
                r = json.loads(p.read_text())
                if not isinstance(r, dict):
                    raise ValueError
                out[p.stem] = r
            except ValueError:
                out[p.stem] = {"task": p.stem, "corrupt": True, "expires": 0, "owner": "?", "paths": [], "branch": None}
        return out

    def _write(self, task, r):
        tmp = self.res / f".{task}.tmp"
        with open(tmp, "w") as f:
            f.write(json.dumps(r, indent=2)); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, self._path(task))  # atomic

    def expired(self, r):
        return r.get("expires", 0) <= self.now()

    @staticmethod
    def norm_paths(paths):
        out = []
        for x in paths:
            n = posixpath.normpath(x.strip()) if x and x.strip() else ""
            if n in ("", ".") or n.startswith("/") or n == ".." or n.startswith("../"):
                raise ValueError(f"invalid path (empty, absolute or outside repo): {x!r}")
            out.append(n)
        return out

    @staticmethod
    def _overlap(a, b):
        for x in a:
            for y in b:
                if x == y or x.startswith(y + "/") or y.startswith(x + "/"):
                    return True
        return False

    def _conflict(self, allr, skip, branch, worktree, paths):
        for t, r in allr.items():
            if t == skip or self.expired(r):
                continue
            if branch and r.get("branch") == branch:
                return f"branch {branch} in use by {t}"
            if worktree and r.get("worktree") == worktree:
                return f"worktree {worktree} in use by {t}"
            if paths and self._overlap(paths, r.get("paths", [])):
                return f"paths overlap with {t} ({r.get('owner')})"
        return None

    def reserve(self, task, owner, branch=None, worktree=None, paths=(), ttl=DEFAULT_TTL, source=""):
        p = self._path(task)
        paths = self.norm_paths(paths)
        if ttl <= 0:
            raise ValueError("ttl must be > 0")
        lock = self._lock()
        try:
            allr = self._all()
            if task in allr:
                cur = allr[task]
                why = "expired; use recover" if self.expired(cur) else f"held by {cur['owner']}"
                return False, f"task {task} already reserved ({why})"
            why = self._conflict(allr, task, branch, worktree, paths)
            if why:
                return False, why
            now = self.now()
            self._write(task, {"task": task, "owner": owner, "branch": branch, "worktree": worktree,
                               "paths": list(paths), "source": source, "created": now, "expires": now + ttl})
            self._log({"event": "reserve", "task": task, "agent": owner, "branch": branch})
            return True, "reserved"
        finally:
            lock.close()

    def _mine(self, task, owner):
        r = self._all().get(task)
        if r is None:
            return None, "no such reservation"
        if r["owner"] != owner:
            return None, f"held by {r['owner']}"
        return r, ""

    def renew(self, task, owner, ttl=DEFAULT_TTL):
        lock = self._lock()
        try:
            r, err = self._mine(task, owner)
            if not r:
                return False, err
            if self.expired(r):
                return False, "expired; use recover"
            r["expires"] = self.now() + ttl
            self._write(task, r)
            return True, "renewed"
        finally:
            lock.close()

    def release(self, task, owner):
        lock = self._lock()
        try:
            r, err = self._mine(task, owner)
            if not r:
                return False, err
            self._path(task).unlink()
            self._log({"event": "release", "task": task, "agent": owner})
            return True, "released"
        finally:
            lock.close()

    def recover(self, task, by):
        """Take over an expired reservation. Previous owner and the takeover are logged."""
        lock = self._lock()
        try:
            r = self._all().get(task)
            if r is None:
                return False, "no such reservation"
            if not self.expired(r):
                return False, f"not expired (held by {r['owner']})"
            prev = r["owner"]
            why = self._conflict(self._all(), task, r.get("branch"), r.get("worktree"), r.get("paths", []))
            if why:
                return False, f"cannot recover: {why}"
            now = self.now()
            r.update(owner=by, expires=now + DEFAULT_TTL, recovered_from=prev, recovered_at=now)
            self._write(task, r)
            self._log({"event": "recover", "task": task, "agent": by, "note": f"from {prev}"})
            return True, f"recovered from {prev}; verify with resume-check before continuing"
        finally:
            lock.close()

    def list(self):
        return [dict(r, state="expired" if self.expired(r) else "active") for r in self._all().values()]

    def _log(self, rec):
        rec = {"ts": self.now(), **{k: redact(str(v)) if isinstance(v, str) else v for k, v in rec.items()}}
        with open(self.logf, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.write(json.dumps(rec, sort_keys=True) + "\n")

    def log(self, task, agent, status, **kw):
        if status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        self._log({"event": "activity", "task": task, "agent": agent, "status": status,
                   **{k: v for k, v in kw.items() if v is not None}})

    def read_log(self):
        if not self.logf.exists():
            return []
        out = []
        for l in self.logf.read_text().splitlines():
            try:
                out.append(json.loads(l))
            except ValueError:
                pass  # tolerate a partial trailing line from a crash
        return out


def parse_handover(text):
    """Return ({field: value}, [duplicate field names]) from '- Field: value' lines (indented lines continue the value)."""
    out, dups, cur = {}, [], None
    for line in text.splitlines():
        m = re.match(r"^-\s+([^:]+?)(?:\s*\([^)]*\))?:\s*(.*)$", line)
        if m:
            cur = m.group(1).strip()
            if cur in out:
                dups.append(cur)
            out[cur] = m.group(2).strip()
        elif cur and line.startswith("  ") and line.strip():
            out[cur] += " " + line.strip()
        else:
            cur = None
    return out, dups


def validate_handover(text, root=None):
    """Independent review evidence must be `reviewer=<id> session=<id> record=<path>`; reviewer must differ
    from the task owner; with `root`, the record file must exist."""
    errs = []
    f, dups = parse_handover(text)
    for d in dups:
        errs.append(f"duplicate field: {d}")
    for field in HANDOVER_FIELDS:
        if field not in f:
            errs.append(f"missing field: {field}")
        elif not f[field]:
            errs.append(f"empty field: {field}")
    for p in SECRET_PATTERNS:
        if p.search(text):
            errs.append("possible secret in handover")
            break
    st = f.get("Status", "").lower()
    if st:
        m = re.match(r"(in progress|implemented|reviewed|merged|deployed)\b", st)
        if not m:
            errs.append(f"status must start with one of {STATUSES}: {f['Status']!r}")
        else:
            first = m.group(1)
            if first in ("reviewed", "merged", "deployed"):
                ev = EVIDENCE_RE.match(f.get("Independent review evidence", ""))
                if not ev:
                    errs.append(f"status '{first}' requires evidence 'reviewer=<id> session=<id> record=<path>'")
                else:
                    owner = f.get("Task ID / reservation owner", "").split(" / ")[-1].strip().lower()
                    if ev["reviewer"].lower() == owner or ev["session"].lower() == owner:
                        errs.append("reviewer must differ from the task owner")
                    if root is not None and not (Path(root) / ev["record"]).is_file():
                        errs.append(f"review record not found: {ev['record']}")
            if first == "implemented" and NO_RESULTS.match(f.get("Commands and actual results", "")):
                errs.append("status 'implemented' requires actual command results")
    return errs


def _git(repo, *a):
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def resume_check(handover_text, repo, run=None, timeout=600):
    """Compare handover claims with the repository. Returns (ok, findings)."""
    f, _ = parse_handover(handover_text)
    find, ok = [], True
    parts = [x.strip() for x in f.get("Repository / branch / commit", "").split(" / ")]
    branch = parts[-2] if len(parts) >= 3 else None
    commit = parts[-1].split()[0] if parts and parts[-1] else None
    rc, cur = _git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if rc != 0:
        return False, ["not a git repository"]
    if cur == "HEAD":
        ok = False; find.append("detached HEAD")
    if not branch:
        ok = False; find.append("handover has no parseable branch")
    elif branch != cur:
        ok = False; find.append(f"branch mismatch: handover {branch}, repo {cur}")
    else:
        find.append(f"branch ok: {cur}")
    if commit and re.fullmatch(r"[0-9a-f]{7,40}", commit):
        rc, _ = _git(repo, "merge-base", "--is-ancestor", commit, "HEAD")
        if rc == 0:
            rc2, n = _git(repo, "rev-list", "--count", f"{commit}..HEAD")
            find.append(f"commit {commit} is in HEAD; {n} commit(s) since handover" + ("" if n == "0" else " (review them)"))
        else:
            ok = False; find.append(f"commit {commit} not in HEAD")
    else:
        ok = False; find.append("handover has no verifiable commit hash")
    rc, dirty = _git(repo, "status", "--porcelain")
    if dirty:
        ok = False; find.append("working tree not clean")
    else:
        find.append("working tree clean")
    if run and ok:
        try:
            r = subprocess.run(run, shell=True, cwd=repo, capture_output=True, text=True, timeout=timeout)  # operator-supplied command
            if r.returncode:
                ok = False
            find.append(f"tests command exit {r.returncode}: {run}")
            tail = (r.stdout + r.stderr).strip().splitlines()[-5:]
            find.extend("  | " + l for l in tail)
        except subprocess.TimeoutExpired:
            ok = False; find.append(f"tests command timed out after {timeout}s")
    elif run:
        find.append("tests not run: earlier checks failed")
    else:
        find.append("tests not run (no --run)")
    return ok, find


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("reserve")
    p.add_argument("--task", required=True); p.add_argument("--owner", required=True)
    p.add_argument("--branch"); p.add_argument("--worktree"); p.add_argument("--paths", nargs="*", default=[])
    p.add_argument("--ttl", type=int, default=DEFAULT_TTL); p.add_argument("--source", default="")
    p = sub.add_parser("renew"); p.add_argument("--task", required=True); p.add_argument("--owner", required=True); p.add_argument("--ttl", type=int, default=DEFAULT_TTL)
    p = sub.add_parser("release"); p.add_argument("--task", required=True); p.add_argument("--owner", required=True)
    p = sub.add_parser("recover"); p.add_argument("--task", required=True); p.add_argument("--by", required=True)
    sub.add_parser("list")
    p = sub.add_parser("log")
    p.add_argument("--task", required=True); p.add_argument("--agent", required=True); p.add_argument("--status", required=True)
    for k in ("repo", "branch", "commit", "tests", "review", "note"):
        p.add_argument(f"--{k}")
    p = sub.add_parser("validate-handover"); p.add_argument("file", type=Path); p.add_argument("--root", type=Path, default=Path.cwd())
    p = sub.add_parser("resume-check")
    p.add_argument("--handover", type=Path, required=True); p.add_argument("--repo", type=Path, required=True); p.add_argument("--run")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "validate-handover":
            errs = validate_handover(a.file.read_text(), a.root)
            print("\n".join(errs) if errs else "ok")
            return 1 if errs else 0
        if a.cmd == "resume-check":
            ok, find = resume_check(a.handover.read_text(), a.repo, a.run)
            print("\n".join(find)); print("ok" if ok else "NOT SAFE TO RESUME")
            return 0 if ok else 1
        s = Store(a.state)
        if a.cmd == "reserve":
            ok, m = s.reserve(a.task, a.owner, a.branch, a.worktree, a.paths, a.ttl, a.source)
        elif a.cmd == "renew":
            ok, m = s.renew(a.task, a.owner, a.ttl)
        elif a.cmd == "release":
            ok, m = s.release(a.task, a.owner)
        elif a.cmd == "recover":
            ok, m = s.recover(a.task, a.by)
        elif a.cmd == "list":
            for r in s.list():
                print(json.dumps(r, sort_keys=True))
            return 0
        elif a.cmd == "log":
            s.log(a.task, a.agent, a.status, repo=a.repo, branch=a.branch, commit=a.commit, tests=a.tests, review=a.review, note=a.note)
            return 0
        print(m)
        return 0 if ok else 2
    except ValueError as e:
        print(f"error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
