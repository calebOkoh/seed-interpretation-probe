"""Running automation: drive a week's features through the pipeline on the week's own branch.

Each week gets its own branch, chained off the previous week, and is optionally merged into master
and tagged once every feature has passed validation and review.
"""

import json
from pathlib import Path

from . import gitops, pipeline
from .weeks import features_for, known_weeks

ROOT = Path(__file__).resolve().parent.parent
BASE_BRANCH = "master"


def branch_for(week):
    return f"week-{week:02d}"


def base_for(week, root=ROOT):
    """A week builds on the previous week's branch, or on master for the first one."""
    previous = branch_for(week - 1)
    return previous if gitops.branch_exists(previous, root=root) else BASE_BRANCH


def run_week(week, *, live=False, backend="api", commit=True, merge=False, root=ROOT):
    """Run every feature declared for `week`. Returns a summary dict."""
    features = features_for(week)
    if not features:
        return {"week": week, "status": "no-features"}
    # A dirty tree is normal: a week's source is uncommitted until its features commit it. Scope
    # review is what keeps undeclared files out of the commits, so record the state, don't block.
    dirty = [] if gitops.is_clean(root=root) else gitops.git("status", "--porcelain",
                                                             root=root).splitlines()
    branch_state = ("skipped", gitops.current_branch(root=root))
    if commit:
        branch_state = gitops.ensure_branch(branch_for(week), base=base_for(week, root=root), root=root)

    context = pipeline.Context(root=root, live=live, backend=backend)
    records, failed = [], None
    for feature in features:
        record = pipeline.run_feature(feature, context, root=root, commit=commit)
        records.append(record)
        print(f"  [{record['status']:>6}] {feature.id} — {feature.summary}")
        if record["status"] != "ok":
            print(f"           {record.get('error', '')}")
            failed = feature.id
            break

    log_path = pipeline.write_run_log(week, records, root=root)
    summary = {"week": week, "branch": branch_state[1], "branch_state": branch_state[0],
               "features": len(records), "failed": failed, "live": live, "backend": backend,
               "tree_dirty_at_start": len(dirty),
               "run_log": str(log_path.relative_to(root)),
               "status": "ok" if failed is None else "failed"}

    if commit and failed is None:
        gitops.stage([summary["run_log"]], root=root)
        sha = gitops.commit(f"Week {week}: factory run log", root=root)
        summary["run_log_commit"] = sha
        if merge:
            summary["merge"] = gitops.merge_into(BASE_BRANCH, branch_for(week),
                                                 tag=f"week{week}", root=root)
    return summary


def run_weeks(weeks, **kwargs):
    summaries = []
    for week in weeks:
        print(f"\n=== Week {week} ===")
        summary = run_week(week, **kwargs)
        summaries.append(summary)
        print(json.dumps(summary, indent=2))
        if summary["status"] == "failed":
            print(f"stopping: week {week} failed at {summary['failed']}")
            break
    return summaries


def status(root=ROOT):
    """What the factory knows: declared weeks, their branches and last run outcome."""
    rows = []
    for week in known_weeks():
        branch = branch_for(week)
        log = Path(root) / "logs" / "factory" / f"week-{week:02d}.json"
        last = "never run"
        if log.exists():
            records = json.loads(log.read_text())["features"]
            bad = [r["feature"] for r in records if r["status"] != "ok"]
            last = f"{len(records)} features, {'failed: ' + bad[0] if bad else 'all ok'}"
        rows.append({"week": week, "features": len(features_for(week)), "branch": branch,
                     "branch_exists": gitops.branch_exists(branch, root=root), "last_run": last})
    return rows
