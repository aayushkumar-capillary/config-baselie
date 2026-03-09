"""
Build audience_id → filter_id mapping by fetching each audience's detail from IRIS.
Writes output/api_data/audience_filter_mapping.csv and optionally a joined view.

Usage:
    python build_audience_filter_mapping.py

Requires: .env with CAPILLARY_HOST, CAPILLARY_ORG_ID, CAPILLARY_USERNAME, CAPILLARY_PASSWORD.
Reads: output/api_data/audiences.csv (must exist from build_flat_dataframes.py).
Writes: output/api_data/audience_filter_mapping.csv
"""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Project root = parent of script dir
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR
sys.path.insert(0, str(PROJECT_ROOT))

from capillary import CapillaryAPIClient


OUTPUT_DIR = PROJECT_ROOT / "output" / "api_data"
AUDIENCES_CSV = OUTPUT_DIR / "audiences.csv"
MAPPING_CSV = OUTPUT_DIR / "audience_filter_mapping.csv"


def _collect_filter_ids(obj, out: set) -> None:
    """Recursively find values that look like NFS filter IDs (24-char hex)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            k_lower = k.lower()
            if "filter" in k_lower and isinstance(v, str) and len(v) == 24 and all(c in "0123456789abcdef" for c in v.lower()):
                out.add(v)
            _collect_filter_ids(v, out)
    elif isinstance(obj, list):
        for item in obj:
            _collect_filter_ids(item, out)
    elif isinstance(obj, str) and len(obj) == 24 and all(c in "0123456789abcdef" for c in obj.lower()):
        out.add(obj)


def get_filter_ids_from_audience_detail(detail: dict) -> list[str]:
    """Extract NFS filter IDs from audience detail response (any nesting)."""
    ids: set = set()
    _collect_filter_ids(detail, ids)
    return sorted(ids)


def load_audience_ids_from_csv(path: Path, max_audiences: int | None = None) -> list[str]:
    """Read audience ids from audiences.csv (column 'id')."""
    if not path.exists():
        return []
    audience_ids = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if "id" not in (reader.fieldnames or []):
            return []
        for row in reader:
            aid = row.get("id", "").strip()
            if aid and aid.isdigit():
                audience_ids.append(aid)
            if max_audiences and len(audience_ids) >= max_audiences:
                break
    return audience_ids


def main() -> None:
    env_dir = os.getenv("CAPILLARY_EXPORT_OUTPUT_DIR", "").strip()
    output_dir = Path(env_dir) if env_dir else OUTPUT_DIR
    output_dir = output_dir if os.path.isabs(output_dir) else PROJECT_ROOT / output_dir
    audiences_csv = output_dir / "audiences.csv" if output_dir != OUTPUT_DIR else AUDIENCES_CSV
    mapping_csv = output_dir / "audience_filter_mapping.csv" if output_dir != OUTPUT_DIR else MAPPING_CSV

    host = os.getenv("CAPILLARY_HOST", "").strip()
    org_id_s = os.getenv("CAPILLARY_ORG_ID", "").strip()
    username = os.getenv("CAPILLARY_USERNAME", "").strip()
    password = os.getenv("CAPILLARY_PASSWORD", "").strip()
    if not all([host, org_id_s, username, password]):
        print("ERROR: Set CAPILLARY_HOST, CAPILLARY_ORG_ID, CAPILLARY_USERNAME, CAPILLARY_PASSWORD")
        sys.exit(1)
    org_id = int(org_id_s)

    client = CapillaryAPIClient(host=host, org_id=org_id, username=username, password=password)
    token = client.auth()
    if not token:
        print("ERROR: Authentication failed")
        sys.exit(1)
    client.set_token(token)

    audience_ids = load_audience_ids_from_csv(audiences_csv)
    if not audience_ids:
        print("No audience ids found in", audiences_csv)
        sys.exit(1)
    print(f"Found {len(audience_ids)} audiences. Fetching detail for each...")

    mapping: list[tuple[str, str]] = []
    for i, aid in enumerate(audience_ids, 1):
        try:
            resp = client.campaigns.get_audience_by_id(aid)
            data = getattr(resp, "data", resp)
            if isinstance(data, list) and data:
                data = data[0]
            if not isinstance(data, dict):
                continue
            filter_ids = get_filter_ids_from_audience_detail(data)
            for fid in filter_ids:
                mapping.append((aid, fid))
            if i % 50 == 0 or i == len(audience_ids):
                print(f"  {i}/{len(audience_ids)} done, {len(mapping)} mappings so far")
        except Exception as e:
            print(f"  Skip audience {aid}: {e}")

    output_dir.mkdir(parents=True, exist_ok=True)
    with open(mapping_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["audience_id", "filter_id"])
        w.writerows(mapping)
    print(f"Wrote {len(mapping)} rows to {mapping_csv}")
    print("Join: audiences.id = audience_filter_mapping.audience_id, audience_filters._id = audience_filter_mapping.filter_id")
    return


if __name__ == "__main__":
    main()