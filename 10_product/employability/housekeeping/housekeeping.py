"""Housekeeping of the landing Volume (rule 9 of the prototypes guidelines).

Each download run of a source is a folder named by date (YYYYMMDD) with data.json and manifest.json.
Policy, applied per source (never across sources):
  * keep the latest KEEP_GOOD good runs (manifest present and ok = true);
  * never delete the latest good run;
  * failed runs do not count towards KEEP_GOOD and are deleted after FAILED_MAX_AGE_DAYS;
  * paths listed in protected.yaml are never deleted (evidence behind published figures);
  * one-off leftovers listed in protected.yaml under one_off_delete are removed once.
Runs in dry-run mode unless --dry-run false is passed: it prints what it would delete and deletes nothing.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil

import yaml

KEEP_GOOD = 13
FAILED_MAX_AGE_DAYS = 30
RUN_DIR = re.compile(r"^\d{8}$")


def plan(runs, today, protected=()):
    """runs: list of dicts {name, path, ok} for one source. Returns the paths to delete."""
    runs = [r for r in runs if RUN_DIR.match(r["name"])]
    good = sorted((r for r in runs if r["ok"]), key=lambda r: r["name"], reverse=True)
    failed = [r for r in runs if not r["ok"]]
    delete = [r["path"] for r in good[KEEP_GOOD:]]
    for r in failed:
        age = (today - dt.datetime.strptime(r["name"], "%Y%m%d").date()).days
        if age > FAILED_MAX_AGE_DAYS:
            delete.append(r["path"])
    keep_always = {good[0]["path"]} if good else set()
    return [p for p in delete if p not in keep_always and not any(p.startswith(x) for x in protected)]


def _manifest_ok(run_path):
    try:
        with open(os.path.join(run_path, "manifest.json")) as f:
            return bool(json.load(f).get("ok"))
    except Exception:  # no manifest or unreadable: the run failed
        return False


def _remove(path):
    if os.path.isdir(path):
        shutil.rmtree(path)
    else:
        os.remove(path)


def main():
    # Volumes are mounted as normal folders in Databricks jobs, the same way ingest_sources.py writes them.
    # The config path comes as a parameter: __file__ is not defined in a Databricks Python task.
    ap = argparse.ArgumentParser()
    ap.add_argument("--landing", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--dry-run", default="true")
    args = ap.parse_args()
    dry = args.dry_run.lower() != "false"
    with open(args.config) as f:
        cfg = yaml.safe_load(f) or {}
    protected = list(cfg.get("protected_paths") or [])
    today = dt.date.today()
    to_delete = [p for p in (cfg.get("one_off_delete") or [])
                 if os.path.exists(p) and not any(p.startswith(x) for x in protected)]
    for src in sorted(os.listdir(args.landing)):
        src_path = os.path.join(args.landing, src)
        if not os.path.isdir(src_path):
            continue
        runs = [{"name": r, "path": os.path.join(src_path, r), "ok": _manifest_ok(os.path.join(src_path, r))}
                for r in sorted(os.listdir(src_path)) if os.path.isdir(os.path.join(src_path, r))]
        to_delete += plan(runs, today, protected)
    print(f"housekeeping mode={'dry-run' if dry else 'delete'} items={len(to_delete)}")
    for p in to_delete:
        print(("WOULD DELETE " if dry else "DELETE ") + p)
        if not dry:
            try:
                _remove(p)
            except Exception as e:  # already gone: report and continue
                print(f"SKIP {p}: {e}")


if __name__ == "__main__":
    main()
