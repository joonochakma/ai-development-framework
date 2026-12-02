#!/usr/bin/env python3
"""ADF agent coordination: reservations, activity log, handover validation, resume check. Stdlib only.
macOS/Linux only (flock, O_NOFOLLOW).

State lives in --state (default <repo>/.adf-state, git-ignored, created mode 0700). Task ids are opaque
strings and `source` is free text, so any task provider (Trello later, files, issues) can feed it; no
provider integration is implemented.

Ownership model (local, single OS user): `reserve` issues a random token and stores only its SHA-256.
`renew` and `release` need the owner label AND that token (--token or env ADF_RESERVATION_TOKEN).
`recover` only works on an EXPIRED reservation and issues a fresh token. This stops accidents and
mislabelled agents. It does NOT authenticate people or machines: any process running as the same OS user
can read or edit the state directory. Multi-user identity needs an authenticated central store (not built).

Commands:
  reserve --task T --owner O [--branch B] [--worktree W] [--paths P ...] [--ttl SECONDS] [--source S]
  renew --task T --owner O [--ttl SECONDS] [--token X]
  release --task T --owner O [--token X]
  recover --task T --by O          take over an EXPIRED reservation (logged)
  list
  log --task T --agent A --status S [--repo R --branch B --commit C --tests X --review Y --note N]
  validate-handover FILE [--root DIR]
  resume-check --handover FILE --repo DIR [--run CMD]
Exit codes: 0 ok, 1 invalid/mismatch/error, 2 conflict.
"""
import argparse, fcntl, hashlib, hmac, json, math, os, posixpath, re, secrets, stat, subprocess, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adf_secrets

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TTL = 4 * 3600
STATUSES = ("in progress", "implemented", "reviewed", "merged", "deployed")
HANDOVER_FIELDS = ["Task ID / reservation owner", "Repository / branch / commit", "Working tree status",
                   "Scope and acceptance criteria", "Changes and decisions", "Commands and actual results",
                   "Independent review evidence", "Blockers and next action", "Usage metrics", "Status"]
SECRET_PATTERNS = adf_secrets.PATTERNS  # best-effort redaction only; NOT a substitute for a secret scanner
NO_RESULTS = re.compile(r"(?i)^\W*(none|n\.?/?a\.?|nothing|pending|tbd|not (yet )?(run|performed|done|started)|unavailable|-)?\W*$")
EVIDENCE_RE = re.compile(r"^reviewer=(?P<reviewer>\S+)\s+session=(?P<session>\S+)\s+record=(?P<record>\S+)$")
# Review records may only live here, one file per round, and must carry the four header fields below.
REVIEW_RECORD_RE = re.compile(r"docs/review/review-record(?:-[A-Za-z0-9._-]{1,60})?\.md")
RECORD_FIELD_RE = re.compile(r"^- (Reviewer|Session|Reviewed commit|Verdict): *(.*?) *$", re.M)
VERDICTS = ("PASS", "PASS WITH CONDITIONS", "FAIL")
HASH_RE = re.compile(r"[0-9a-f]{64}")
TASK_RE = re.compile(r"[A-Za-z0-9._-]{1,80}")
TOKEN_ENV = "ADF_RESERVATION_TOKEN"
INDEPENDENCE_NOTE = ("note: structured evidence checks format, identity strings, commit and verdict only. It cannot prove the "
                     "reviewer ran in a separate session or that the record is honest; a human must confirm that.")


def redact(s):
    return adf_secrets.redact(s)


def _sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def _ensure_private_dir(p):
    """Create (mode 0700) or verify a state directory: real directory, ours, not group/world-writable."""
    p = Path(p)
    if p.is_symlink():
        raise ValueError(f"state path {p} is a symlink; refusing")
    os.makedirs(p, mode=0o700, exist_ok=True)
    st = os.lstat(p)
    if not stat.S_ISDIR(st.st_mode):
        raise ValueError(f"state path {p} is not a directory")
    if st.st_uid != os.getuid():
        raise ValueError(f"state dir {p} is owned by another user; refusing")
    if st.st_mode & 0o022:
        raise ValueError(f"state dir {p} is group/world-writable; run chmod 700 on it")


def _read_nofollow(path, limit=262144):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise OSError("not a regular file")
        return f.read(limit)


TOKEN_RE = re.compile(r"[0-9a-f]{32}")


def _private_parent(path):
    """The token file's folder must exist, be a real directory owned by this user and not group/world-accessible, so a
    token cannot land in a repository working tree (normally 0755) or a shared folder."""
    parent = Path(path).parent
    st = os.lstat(parent)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        raise ValueError(f"token folder {parent} must be a real directory")
    if st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise ValueError(f"token folder {parent} must be owned by you and mode 0700")


def write_token_file(path, token):
    """Write *token* to *path* with mode 0600 via an O_EXCL temp file and rename (a symlink at *path* is replaced, never
    followed). Returns the path."""
    path = Path(path)
    _private_parent(path)
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"token file {path} exists and is not a regular file")
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".", suffix=".tok")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(token + "\n"); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path


def read_token_file(path):
    """Read a token written by write_token_file: no symlinks, regular file, owner-only folder, exact token shape."""
    _private_parent(path)
    try:
        raw = _read_nofollow(path, 256).decode().strip()
    except (OSError, UnicodeDecodeError) as e:
        raise ValueError(f"cannot read token file {path}: {e}") from None
    if not TOKEN_RE.fullmatch(raw):
        raise ValueError(f"token file {path} does not hold a reservation token")
    return raw


def discard_token_file(path, token):
    """Remove the token file after a successful release, only if it still holds that token."""
    try:
        if read_token_file(path) == token:
            os.unlink(path)
    except (ValueError, OSError):
        pass


def _num(x):
    if not isinstance(x, (int, float)) or isinstance(x, bool):
        return False
    try:
        return math.isfinite(float(x))  # float() raises OverflowError for absurdly large ints
    except (OverflowError, ValueError):
        return False


def valid_reservation(task, r):
    """Schema check applied to every reservation file before it is trusted."""
    if not isinstance(r, dict) or r.get("task") != task:
        return False
    opt_str = lambda k: r.get(k) is None or isinstance(r.get(k), str)
    return (isinstance(r.get("owner"), str) and bool(r["owner"]) and _num(r.get("created")) and _num(r.get("expires"))
            and isinstance(r.get("token_hash"), str) and bool(HASH_RE.fullmatch(r["token_hash"]))
            and opt_str("branch") and opt_str("worktree") and isinstance(r.get("source", ""), str)
            and isinstance(r.get("paths"), list) and all(isinstance(x, str) for x in r["paths"])
            and (r.get("recovered_from") is None or isinstance(r["recovered_from"], str))
            and (r.get("recovered_at") is None or _num(r["recovered_at"])))


class Store:
    def __init__(self, state=None, now=time.time):
        self.dir = Path(state) if state else ROOT / ".adf-state"
        _ensure_private_dir(self.dir)
        self.res = self.dir / "reservations"
        _ensure_private_dir(self.res)
        self.now = now
        self.logf = self.dir / "activity.jsonl"
        self.last_token = None  # set by reserve/recover; shown once, never stored in clear

    def _lock(self):
        f = os.fdopen(os.open(self.dir / ".lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "r+")
        fcntl.flock(f, fcntl.LOCK_EX)
        return f

    def _path(self, task):
        if not TASK_RE.fullmatch(task) or task.startswith("."):
            raise ValueError(f"invalid task id: {task!r}")
        return self.res / f"{task}.json"

    @staticmethod
    def _corrupt(task):
        return {"task": task, "corrupt": True, "expires": 0, "created": 0, "owner": "?", "paths": [], "branch": None,
                "worktree": None, "token_hash": ""}

    def _all(self):
        out = {}
        for p in self.res.glob("*.json"):
            task = p.stem
            if not TASK_RE.fullmatch(task) or task.startswith("."):
                continue
            try:
                r = json.loads(_read_nofollow(p).decode())
                if not valid_reservation(task, r):
                    raise ValueError("schema")
                out[task] = r
            except (ValueError, OSError, RecursionError, OverflowError):  # bad JSON/schema/nesting, symlink, non-file: corrupt+expired
                out[task] = self._corrupt(task)
        return out

    def _write(self, task, r, create_only=False):
        """Atomic write. create_only: fail if the file exists under ANY spelling (link() never replaces, and on a
        case-insensitive filesystem 'Alpha' and 'alpha' are the same name)."""
        fd, tmp = tempfile.mkstemp(dir=self.res, prefix=".", suffix=".tmp")  # unique, O_EXCL, mode 0600
        try:
            with os.fdopen(fd, "w") as f:
                f.write(json.dumps(r, indent=2)); f.flush(); os.fsync(f.fileno())
            if create_only:
                os.link(tmp, self._path(task)); os.unlink(tmp)
            else:
                os.replace(tmp, self._path(task))  # atomic; replaces a symlink, never follows it
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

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

    def default_token_path(self, task):
        """<state>/tokens/<task>.token. The folder is created owner-only. Never read implicitly: renew/release must be
        told the path, so holding the reservation still means knowing where the token is (accident prevention, not auth)."""
        self._path(task)
        d = self.dir / "tokens"
        _ensure_private_dir(d)
        return d / f"{task}.token"

    def _issue_token(self):
        self.last_token = secrets.token_hex(16)
        return _sha(self.last_token)

    def reserve(self, task, owner, branch=None, worktree=None, paths=(), ttl=DEFAULT_TTL, source=""):
        self._path(task)
        paths = self.norm_paths(paths)
        if not owner or not owner.strip():
            raise ValueError("owner must not be empty")
        if not _num(ttl) or ttl <= 0:
            raise ValueError("ttl must be > 0")
        lock = self._lock()
        try:
            allr = self._all()
            alias = next((t for t in allr if t.lower() == task.lower() and t != task), None)
            if alias:  # case-insensitive filesystems (default macOS) would map both ids to one file
                return False, f"task {task} collides with existing task {alias} (ids are case-insensitive)"
            if task in allr:
                cur = allr[task]
                why = "expired; use recover" if self.expired(cur) else f"held by {cur['owner']}"
                return False, f"task {task} already reserved ({why})"
            why = self._conflict(allr, task, branch, worktree, paths)
            if why:
                return False, why
            now = self.now()
            try:
                self._write(task, {"task": task, "owner": owner, "branch": branch, "worktree": worktree,
                                   "paths": list(paths), "source": redact(source), "created": now, "expires": now + ttl,
                                   "token_hash": self._issue_token()}, create_only=True)
            except FileExistsError:
                self.last_token = None
                return False, f"task {task} already reserved (file exists)"
            self._log({"event": "reserve", "task": task, "agent": owner, "branch": branch})
            return True, "reserved"
        finally:
            lock.close()

    def _mine(self, task, owner, token):
        r = self._all().get(task)
        if r is None:
            return None, "no such reservation"
        if r["owner"] != owner:
            return None, f"held by {r['owner']}"
        if not token or not r["token_hash"] or not hmac.compare_digest(_sha(token), r["token_hash"]):
            return None, "ownership not verified: missing or wrong reservation token"
        return r, ""

    def renew(self, task, owner, ttl=DEFAULT_TTL, token=None):
        if not _num(ttl) or ttl <= 0:
            raise ValueError("ttl must be > 0")
        lock = self._lock()
        try:
            r, err = self._mine(task, owner, token)
            if not r:
                return False, err
            if self.expired(r):
                return False, "expired; use recover"
            r["expires"] = self.now() + ttl
            self._write(task, r)
            return True, "renewed"
        finally:
            lock.close()

    def release(self, task, owner, token=None):
        lock = self._lock()
        try:
            r, err = self._mine(task, owner, token)
            if not r:
                return False, err
            self._path(task).unlink()
            self._log({"event": "release", "task": task, "agent": owner})
            return True, "released"
        finally:
            lock.close()

    def recover(self, task, by):
        """Take over an expired reservation. Previous owner and the takeover are logged. Active ones are never taken."""
        if not by or not by.strip():
            raise ValueError("--by must not be empty")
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
            r.pop("corrupt", None)
            r.update(owner=by, created=r.get("created", now) or now, expires=now + DEFAULT_TTL, recovered_from=prev,
                     recovered_at=now, token_hash=self._issue_token())
            r.setdefault("source", "")
            self._write(task, r)
            self._log({"event": "recover", "task": task, "agent": by, "note": f"from {prev}"})
            return True, f"recovered from {prev}; verify with resume-check before continuing"
        finally:
            lock.close()

    def list(self):
        return [{k: v for k, v in dict(r, state="expired" if self.expired(r) else "active").items() if k != "token_hash"}
                for r in self._all().values()]

    def _log(self, rec):
        rec = {"ts": self.now(), **{k: redact(str(v)) if isinstance(v, str) else v for k, v in rec.items()}}
        fd = os.open(self.logf, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.write(json.dumps(rec, sort_keys=True) + "\n")
            f.flush(); os.fsync(f.fileno())

    def log(self, task, agent, status, **kw):
        if status not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        self._log({"event": "activity", "task": task, "agent": agent, "status": status,
                   **{k: v for k, v in kw.items() if v is not None}})

    def read_log(self):
        if not self.logf.exists():
            return []
        out = []
        for l in _read_nofollow(self.logf, 1 << 30).decode(errors="replace").splitlines():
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


def read_review_record(root, rel):
    """Load a review record. Returns (fields, errors). The path must match REVIEW_RECORD_RE (inside docs/review/,
    no traversal), every component must be a real directory/file (no symlinks), and the file must carry
    Reviewer, Session, Reviewed commit and Verdict fields exactly once."""
    if not REVIEW_RECORD_RE.fullmatch(rel):
        return None, [f"review record must be docs/review/review-record[-name].md, got {rel!r}"]
    cur = Path(root).resolve()
    parts = rel.split("/")
    for i, part in enumerate(parts):
        cur = cur / part
        try:
            st = os.lstat(cur)
        except OSError:
            return None, [f"review record not found: {rel}"]
        if stat.S_ISLNK(st.st_mode):
            return None, [f"review record path contains a symlink: {part}"]
        if i < len(parts) - 1 and not stat.S_ISDIR(st.st_mode):
            return None, [f"review record path component is not a directory: {part}"]
        if i == len(parts) - 1 and not stat.S_ISREG(st.st_mode):
            return None, [f"review record is not a regular file: {rel}"]
    try:
        text = _read_nofollow(cur).decode()
    except (OSError, UnicodeDecodeError) as e:
        return None, [f"review record unreadable: {e}"]
    fields, errs = {}, []
    for k, v in RECORD_FIELD_RE.findall(text):
        if k in fields:
            errs.append(f"review record repeats field: {k}")
        fields[k] = v
    for k in ("Reviewer", "Session", "Reviewed commit", "Verdict"):
        if not fields.get(k):
            errs.append(f"review record missing field: {k}")
    if fields.get("Verdict") and fields["Verdict"] not in VERDICTS:
        errs.append(f"review record verdict must be one of {VERDICTS}: {fields['Verdict']!r}")
    if fields.get("Reviewed commit") and not re.fullmatch(r"[0-9a-f]{7,40}", fields["Reviewed commit"]):
        errs.append(f"review record commit is not a hex hash: {fields['Reviewed commit']!r}")
    return fields, errs


def _handover_commit(f):
    parts = [x.strip() for x in f.get("Repository / branch / commit", "").split(" / ")]
    c = parts[-1].split()[0] if parts and parts[-1] else ""
    return c if re.fullmatch(r"[0-9a-f]{7,40}", c) else None


def validate_handover(text, root=None):
    """Independent review evidence must be `reviewer=<id> session=<id> record=<path>` where the record is a
    file under docs/review/ whose Reviewer, Session, Reviewed commit and Verdict fields match. `root` is
    required for reviewed/merged/deployed. This is a structural check; it cannot prove independence."""
    errs = []
    f, dups = parse_handover(text)
    for d in dups:
        errs.append(f"duplicate field: {d}")
    for field in HANDOVER_FIELDS:
        if field not in f:
            errs.append(f"missing field: {field}")
        elif not f[field]:
            errs.append(f"empty field: {field}")
    if adf_secrets.find(text):
        errs.append("possible secret in handover")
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
                    if root is None:
                        errs.append("cannot verify the review record without a repository root")
                    else:
                        rec, rerrs = read_review_record(root, ev["record"])
                        errs += rerrs
                        if rec and not rerrs:
                            if rec["Reviewer"] != ev["reviewer"]:
                                errs.append(f"record reviewer {rec['Reviewer']!r} does not match evidence {ev['reviewer']!r}")
                            if rec["Session"] != ev["session"]:
                                errs.append(f"record session {rec['Session']!r} does not match evidence {ev['session']!r}")
                            if rec["Reviewer"].lower() == owner or rec["Session"].lower() == owner:
                                errs.append("record reviewer must differ from the task owner")
                            hc, rc_ = _handover_commit(f), rec["Reviewed commit"]
                            if not hc:
                                errs.append("handover has no commit hash to compare with the reviewed commit")
                            elif not (hc.startswith(rc_) or rc_.startswith(hc)):
                                errs.append(f"reviewed commit {rc_} is not the handover commit {hc}")
                            if hc and _git(root, "rev-parse", "--git-dir")[0] == 0 and \
                                    _git(root, "cat-file", "-e", f"{rc_}^{{commit}}")[0] != 0:
                                errs.append(f"reviewed commit {rc_} does not exist in the repository")
                            if rec["Verdict"] == "FAIL":
                                errs.append("review verdict is FAIL; status cannot be reviewed")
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
    def token_out(p):
        p.add_argument("--token-file", help="where to write the token (default <state>/tokens/<task>.token); its folder must be "
                                            "owner-only (0700)")
        p.add_argument("--print-token", action="store_true", help="print the token instead of writing a file (not recommended)")

    def token_in(p):
        p.add_argument("--token-file", help="read the token from this file (recommended)")
        p.add_argument("--token", help="the token itself (visible in the process list and in any captured command line)")

    p = sub.add_parser("reserve")
    p.add_argument("--task", required=True); p.add_argument("--owner", required=True)
    p.add_argument("--branch"); p.add_argument("--worktree"); p.add_argument("--paths", nargs="*", default=[])
    p.add_argument("--ttl", type=int, default=DEFAULT_TTL); p.add_argument("--source", default=""); token_out(p)
    p = sub.add_parser("renew"); p.add_argument("--task", required=True); p.add_argument("--owner", required=True); p.add_argument("--ttl", type=int, default=DEFAULT_TTL); token_in(p)
    p = sub.add_parser("release"); p.add_argument("--task", required=True); p.add_argument("--owner", required=True); token_in(p)
    p = sub.add_parser("recover"); p.add_argument("--task", required=True); p.add_argument("--by", required=True); token_out(p)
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
            text = a.file.read_text()
            errs = validate_handover(text, a.root)
            print("\n".join(errs) if errs else "ok")
            if not errs and EVIDENCE_RE.match(parse_handover(text)[0].get("Independent review evidence", "")):
                print(INDEPENDENCE_NOTE)
            return 1 if errs else 0
        if a.cmd == "resume-check":
            ok, find = resume_check(a.handover.read_text(), a.repo, a.run)
            print("\n".join(find)); print("ok" if ok else "NOT SAFE TO RESUME")
            return 0 if ok else 1
        s = Store(a.state)
        if a.cmd in ("reserve", "recover") and a.print_token and a.token_file:
            raise ValueError("use either --token-file or --print-token, not both")
        if a.cmd in ("renew", "release"):
            given = [x for x in (a.token, a.token_file) if x]
            if len(given) > 1:
                raise ValueError("use either --token-file or --token, not both")
            token = read_token_file(a.token_file) if a.token_file else (a.token or os.environ.get(TOKEN_ENV))
        if a.cmd in ("reserve", "recover"):
            if a.cmd == "reserve":
                ok, m = s.reserve(a.task, a.owner, a.branch, a.worktree, a.paths, a.ttl, a.source)
            else:
                ok, m = s.recover(a.task, a.by)
            if ok:
                print(m)
                if a.print_token:
                    print(f"token: {s.last_token}")
                    print("(shown because --print-token was given; anything that captures this output now holds it)")
                else:
                    path = write_token_file(Path(a.token_file) if a.token_file else s.default_token_path(a.task), s.last_token)
                    print(f"token written to {path} (mode 0600; not shown). Pass --token-file {path} to renew/release.")
                return 0
        elif a.cmd == "renew":
            ok, m = s.renew(a.task, a.owner, a.ttl, token)
        elif a.cmd == "release":
            ok, m = s.release(a.task, a.owner, token)
            if ok and a.token_file:
                discard_token_file(Path(a.token_file), token)
        elif a.cmd == "list":
            for r in s.list():
                print(json.dumps(r, sort_keys=True))
            return 0
        elif a.cmd == "log":
            s.log(a.task, a.agent, a.status, repo=a.repo, branch=a.branch, commit=a.commit, tests=a.tests, review=a.review, note=a.note)
            return 0
        print(m)
        return 0 if ok else 2
    except (ValueError, OSError) as e:
        print(f"error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
