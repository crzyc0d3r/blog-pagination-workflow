"""Replay the ticket and check that test results belong to this revision."""

import argparse
import difflib
import hashlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGES = (("build", "test_posts.Builder", 5), ("review", "test_posts", 21))


def revision():
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(ROOT.glob("*.py"))
    }


def plan():
    from before import get_posts
    from server import POSTS

    _, original = get_posts(POSTS, "")
    return {
        "ticket": "Paginate GET /posts without changing publication order.",
        "baseline_rows": len(original["items"]),
        "requirements": [
            "Default to page one and return at most ten posts.",
            "Provide total and next_page. Return an empty list past the end.",
            "Reject malformed input and page zero with HTTP 400.",
        ],
    }


def change():
    def lines(filename):
        return (ROOT / filename).read_text(encoding="utf-8").splitlines(keepends=True)

    return "".join(difflib.unified_diff(
        lines("before.py"), lines("posts.py"), fromfile="a/posts.py", tofile="b/posts.py"
    ))


def replay(folder):
    folder.mkdir(exist_ok=True, parents=True)
    session = {"state": "running", "sources": revision(), "checks": {}}

    def save():
        (folder / "session.json").write_text(json.dumps(session, indent=2) + "\n", encoding="utf-8")

    save()
    session["plan"] = plan()
    print(f"Plan    {session['plan']['baseline_rows']} rows before pagination")
    (folder / "change.diff").write_text(change(), encoding="utf-8")
    session["diff"] = "change.diff"
    save()

    for stage, suite_name, expected in STAGES:
        suite = unittest.defaultTestLoader.loadTestsFromName(suite_name)
        log = io.StringIO()
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        passed = (result.wasSuccessful() and not result.skipped
                  and result.testsRun == expected and revision() == session["sources"])
        session["checks"][stage] = {
            "suite": suite_name,
            "ran": result.testsRun,
            "passed": passed,
            "log": log.getvalue().splitlines(),
        }
        if not passed:
            session["state"] = "failed"
            save()
            raise SystemExit(f"{stage} failed, count changed or sources changed\n{log.getvalue()}")
        print(f"{stage.title():8}{expected} tests passed")
        save()
    session["state"] = "verified"
    save()


def check(folder):
    session = json.loads((folder / "session.json").read_text(encoding="utf-8"))
    if session["state"] != "verified" or session["sources"] != revision():
        raise SystemExit("Incomplete or stale verification. Run the workflow again.")
    for stage, suite, expected in STAGES:
        evidence = session["checks"][stage]
        if (evidence["suite"], evidence["ran"], evidence["passed"]) != (suite, expected, True):
            raise SystemExit(f"Missing a passing {stage} result.")
    if (folder / "change.diff").read_text(encoding="utf-8") != change():
        raise SystemExit("Saved diff does not match this revision.")
    print("Verified current sources and diff against both test runs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "run")
    parser.add_argument("--check", action="store_true", help="Check existing evidence only")
    args = parser.parse_args()
    try:
        if not args.check:
            replay(args.out)
        check(args.out)
    except (OSError, ValueError, TypeError, KeyError) as error:
        sys.exit(f"Cannot verify session: {error}")
