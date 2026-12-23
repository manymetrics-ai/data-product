"""Download every enabled source of the product into the landing Volume, as is.

Each run writes, per source:
  <landing>/<source_name>/<run_date>/data.<format>
  <landing>/<source_name>/<run_date>/_manifest.json  (source, url, licence, citation,
                                                       extracted_at, http_status, bytes, sha256)
The landing Volume is not bronze: files are kept untouched for the pipeline to validate.
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml


def run(sources_file: str, landing: str, timeout: int = 60) -> int:
    sources = yaml.safe_load(Path(sources_file).read_text(encoding="utf-8"))["sources"]
    now = datetime.now(timezone.utc)
    run_date = now.strftime("%Y%m%d")
    failures = 0
    for src in sources:
        name = src["source_name"]
        if not src.get("enabled") or not src.get("url"):
            print(f"skip {name}: disabled or without url")
            continue
        target = Path(landing) / name / run_date
        target.mkdir(parents=True, exist_ok=True)
        try:
            resp = requests.get(src["url"], timeout=timeout)
            status = resp.status_code
            body = resp.content
        except requests.RequestException as exc:
            status, body = None, b""
            print(f"error {name}: {exc}")
        ok = status == 200 and len(body) > 0
        if ok:
            (target / f"data.{src['format']}").write_bytes(body)
        manifest = {
            "source_name": name,
            "publisher": src["publisher"],
            "url": src["url"],
            "licence": src["licence"],
            "citation": src["citation"],
            "extracted_at": now.isoformat(),
            "http_status": status,
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest() if ok else None,
            "ok": ok,
        }
        (target / "_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
        print(f"{'ok' if ok else 'FAIL'} {name}: status={status} bytes={len(body)}")
        failures += 0 if ok else 1
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources", required=True)
    parser.add_argument("--landing", required=True, help="/Volumes/<catalog>/<schema>/<volume>")
    args = parser.parse_args()
    failed = run(args.sources, args.landing)
    if failed:
        # Fail the task only when a source could not be downloaded; never call sys.exit(0)
        raise RuntimeError(f"{failed} source(s) failed; see the lines marked FAIL above")
    print("All enabled sources downloaded.")
