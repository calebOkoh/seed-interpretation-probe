"""Verify and version the Week 3 case set.

Standard library only. Checks the fixed 4 development / 8 final split, validates the
case schema, confirms that no public file leaks intended behavior or expected
outcomes, and writes cases/MANIFEST.json with a content digest per case.

This tool is NOT a protected reader: it digests the sealed files without printing or
copying their contents.

Usage:  python3 tools/cases_manifest.py [--write]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "cases" / "development"
PUB = ROOT / "cases" / "final" / "public"
PROT = ROOT / "cases" / "final" / "protected"
MANIFEST = ROOT / "cases" / "MANIFEST.json"

LEAK_KEYS = {"intended_behavior", "protected_tests", "expected", "answers"}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def check(cond: bool, msg: str, failures: list[str]) -> None:
    if not cond:
        failures.append(msg)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="write cases/MANIFEST.json")
    args = ap.parse_args()

    failures: list[str] = []
    dev = sorted(DEV.glob("DEV-*.json"))
    pub = sorted(PUB.glob("FINAL-*.json"))
    prot = sorted(PROT.glob("FINAL-*.answers.json"))

    check(len(dev) == 4, f"expected 4 development cases, found {len(dev)}", failures)
    check(len(pub) == 8, f"expected 8 final public cases, found {len(pub)}", failures)
    check(len(prot) == 8, f"expected 8 protected answer files, found {len(prot)}", failures)

    entries = []
    owner_pending = 0

    for p in dev:
        c = load(p)
        check(c.get("split") == "development", f"{p.name}: split must be 'development'", failures)
        for key in ("id", "version", "seed", "ambiguities", "intended_behavior"):
            check(key in c, f"{p.name}: missing '{key}'", failures)
        check(bool(c.get("ambiguities")), f"{p.name}: no ambiguities declared", failures)
        owner_pending += sum(
            1 for f in c.get("intended_behavior", []) if f.get("source") == "owner_pending"
        )
        entries.append({"id": c["id"], "split": "development", "version": c["version"],
                        "path": str(p.relative_to(ROOT)), "digest": digest(p),
                        "ambiguities": len(c.get("ambiguities", [])),
                        "facts": len(c.get("intended_behavior", []))})

    for p in pub:
        c = load(p)
        check(c.get("split") == "final", f"{p.name}: split must be 'final'", failures)
        leaked = LEAK_KEYS & set(c.keys())
        check(not leaked, f"{p.name}: LEAK — public file contains {sorted(leaked)}", failures)
        check("intended_behavior" not in p.read_text(encoding="utf-8"),
              f"{p.name}: LEAK — 'intended_behavior' appears in public text", failures)
        answers = PROT / f"{c['id']}.answers.json"
        check(answers.exists(), f"{c['id']}: missing protected answers file", failures)
        entry = {"id": c["id"], "split": "final", "version": c["version"],
                 "path": str(p.relative_to(ROOT)), "digest": digest(p),
                 "ambiguities": len(c.get("ambiguities", []))}
        if answers.exists():
            entry["protected_digest"] = digest(answers)
        entries.append(entry)

    ids = [e["id"] for e in entries]
    check(len(ids) == len(set(ids)), "duplicate case ids", failures)
    check(len(ids) == 12, f"expected 12 cases in total, found {len(ids)}", failures)

    manifest = {
        "case_set_version": "1.0",
        "split": {"development": len(dev), "final": len(pub)},
        "total_cases": len(entries),
        "owner_pending_development_facts": owner_pending,
        "cases": entries,
    }

    for line in (
        f"development cases : {len(dev)}",
        f"final public cases: {len(pub)}",
        f"protected answers : {len(prot)}",
        f"owner_pending dev facts: {owner_pending}",
    ):
        print(line)

    if failures:
        print("\nFAILURES:")
        for f in failures:
            print(f"  - {f}")
        return 1

    print("\nAll checks passed: fixed 4/8 split, schema valid, no public leakage.")
    if args.write:
        MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"manifest -> {MANIFEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
