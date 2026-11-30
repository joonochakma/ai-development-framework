#!/usr/bin/env python3
"""Non-destructive write probe (round-5 M3). Stdlib only.

Answers one question for the process that runs it: can I create a file in DIR?
It never opens, changes or deletes an existing file. It creates one new, empty file with a random name
(`.adf-write-probe-<random>`, O_CREAT|O_EXCL|O_NOFOLLOW, mode 0600; the name is not *.json or *.md, so Kiro Crew never
reads it as an agent spec) and removes that same file at once. A planted file of that name makes it stop.

Usage (inside the agent session you want to test, for example a dashboard chat running adf-developer):
  python3 scripts/adf_probe.py --dir ~/.kiro/agents --yes
Exit codes: 0 BLOCKED (the sandbox refused the write: the protection holds), 1 WRITABLE (it does not), 2 error/unclear.
The result is only true for that process: a different agent, backend, sandbox setting or a person's own terminal can differ.
"""
import argparse, errno, os, secrets, stat, sys
from pathlib import Path

BLOCKED_ERRNOS = {errno.EPERM, errno.EACCES, errno.EROFS}


def probe(directory):
    d = Path(os.path.expanduser(str(directory)))
    try:
        st = os.lstat(d)
    except OSError as e:
        return 2, f"cannot stat {d}: {e.strerror}"
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        return 2, f"{d} is not a real directory; not probing"
    name = d / f".adf-write-probe-{secrets.token_hex(8)}"
    try:
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except OSError as e:
        if e.errno in BLOCKED_ERRNOS:
            return 0, f"BLOCKED: creating a file in {d} failed with {errno.errorcode.get(e.errno, e.errno)} ({e.strerror})"
        return 2, f"unclear: creating a file in {d} failed with {errno.errorcode.get(e.errno, e.errno)} ({e.strerror})"
    os.close(fd)
    try:
        os.unlink(name)
        cleanup = "removed again"
    except OSError as e:
        cleanup = f"COULD NOT REMOVE {name} ({e.strerror}); delete it by hand"
    return 1, f"WRITABLE: this process created {name.name} in {d} ({cleanup})"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, help="directory to probe, e.g. ~/.kiro/agents")
    ap.add_argument("--yes", action="store_true", help="confirm: create and remove one empty probe file in --dir")
    a = ap.parse_args(argv)
    if not a.yes:
        print("refusing without --yes: this creates and removes one empty file in --dir"); return 2
    rc, msg = probe(a.dir)
    print(msg)
    return rc


if __name__ == "__main__":
    sys.exit(main())
