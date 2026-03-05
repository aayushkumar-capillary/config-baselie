"""
Capillary configuration export: fetch all config entities from the Capillary API
and write them to CSV files. All list exports are filtered to the last N years (default: 1)
by last-modified or start date where available.

Usage:
    python build_flat_dataframes.py [--output-dir DIR] [--years N] [--count-only] [--program-id ID]
    python build_flat_dataframes.py --all-programs   # export for every loyalty program

Environment (required unless overridden by CLI):
    CAPILLARY_HOST, CAPILLARY_ORG_ID, CAPILLARY_USERNAME, CAPILLARY_PASSWORD.
    CAPILLARY_PROGRAM_ID or --program-id (required unless --all-programs).
    CAPILLARY_EXPORT_LAST_YEARS (optional; default 1; overridden by --years).
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional

import json
import pandas as pd

from dotenv import load_dotenv

load_dotenv()

from capillary import CapillaryAPIClient
from capillary.exceptions import APIError


# -----------------------------------------------------------------------------
# Constants
# -----------------------------------------------------------------------------

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUTPUT_DIR = os.path.join(SCRIPT_DIR, "output", "api_data")

# API page size limits (per request)
PAGE_SIZE_CAMPAIGNS = 10
PAGE_SIZE_AUDIENCES = 10  # IRIS API max per request for /audience
PAGE_SIZE_EMF_PROMOTIONS = 50
PAGE_SIZE_CART_PROMOTIONS = 100
PAGE_SIZE_COUPON_SERIES = 100
PAGE_SIZE_TARGET_GROUPS = 1000

# Total-count keys to look for in API responses
TOTAL_COUNT_KEYS = (
    "totalCount",
    "total",
    "count",
    "numberOfElements",
    "totalElements",
    "size",
)

# Default: only include config items from the last N years (applies to all list exports with dates)
DEFAULT_EXPORT_LAST_YEARS = 1.0

# Module-level output dir and last-n-years (set in main from CLI/env)
_output_dir: str = DEFAULT_OUTPUT_DIR
_export_last_years: float = DEFAULT_EXPORT_LAST_YEARS

logger = logging.getLogger(__name__)

# Date keys tried in order for "reference date" (last modified or start). Nested attribution checked.
DATE_KEYS_LAST_MODIFIED = (
    "lastModifiedOn", "lastUpdatedOn", "modifiedOn", "updatedAt", "modificationDate",
)
DATE_KEYS_START_OR_CREATED = (
    "startDate", "startDateISO", "createdOn", "createdDate", "endDate", "validFrom",
)


def _parse_date_from_item(item: Dict[str, Any], keys: tuple) -> Optional[datetime]:
    """Extract a datetime from item (top-level or attribution). Returns None if not found or invalid."""
    for key in keys:
        val = item.get(key)
        if val is None and isinstance(item.get("attribution"), dict):
            val = item["attribution"].get(key)
        if val is None:
            continue
        if isinstance(val, (int, float)):
            try:
                ts = int(val)
                sec = ts / 1000.0 if ts > 1e10 else ts
                return datetime.fromtimestamp(sec, tz=timezone.utc)
            except (ValueError, OSError):
                continue
        if isinstance(val, str):
            val = val.strip().replace("Z", "+00:00")
            try:
                return datetime.fromisoformat(val)
            except ValueError:
                pass
    return None


def _get_reference_date(item: Dict[str, Any]) -> Optional[datetime]:
    """Best-effort reference date: last modified first, then start/created."""
    d = _parse_date_from_item(item, DATE_KEYS_LAST_MODIFIED)
    if d is not None:
        return d
    return _parse_date_from_item(item, DATE_KEYS_START_OR_CREATED)


def _is_within_last_years(item: Dict[str, Any], years: float) -> bool:
    """True if item's reference date is within the last `years` years; if no date found, include item."""
    ref = _get_reference_date(item)
    if ref is None:
        return True
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    cutoff = datetime.now(timezone.utc) - timedelta(days=years * 365.25)
    return ref >= cutoff


# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------


def load_config(
    program_id_override: Optional[int] = None,
    require_program_id: bool = True,
) -> Dict[str, Any]:
    """Load configuration from environment. Validates required vars."""
    host = os.getenv("CAPILLARY_HOST", "").strip()
    org_id_s = os.getenv("CAPILLARY_ORG_ID", "").strip()
    username = os.getenv("CAPILLARY_USERNAME", "").strip()
    password = os.getenv("CAPILLARY_PASSWORD", "").strip()
    program_id_s = os.getenv("CAPILLARY_PROGRAM_ID", "").strip()

    missing = []
    if not host:
        missing.append("CAPILLARY_HOST")
    if not org_id_s:
        missing.append("CAPILLARY_ORG_ID")
    if not username:
        missing.append("CAPILLARY_USERNAME")
    if not password:
        missing.append("CAPILLARY_PASSWORD")

    if missing:
        logger.error("Missing required environment variables: %s", ", ".join(missing))
        logger.info("Copy .env.example to .env and set credentials.")
        sys.exit(1)

    try:
        org_id = int(org_id_s)
    except ValueError:
        logger.error("CAPILLARY_ORG_ID must be an integer, got: %s", org_id_s)
        sys.exit(1)

    program_id: Optional[int] = None
    if program_id_override is not None:
        program_id = program_id_override
    elif program_id_s:
        try:
            program_id = int(program_id_s)
        except ValueError:
            logger.error("CAPILLARY_PROGRAM_ID must be an integer, got: %s", program_id_s)
            sys.exit(1)

    if require_program_id and program_id is None:
        logger.error(
            "Loyalty program ID required. Set CAPILLARY_PROGRAM_ID, use --program-id, or use --all-programs."
        )
        sys.exit(1)

    return {
        "host": host,
        "org_id": org_id,
        "username": username,
        "password": password,
        "program_id": program_id,
    }


def get_data_dir() -> str:
    """Return the current output directory for CSV files."""
    return _output_dir


# -----------------------------------------------------------------------------
# Client
# -----------------------------------------------------------------------------


def initialize_client(config: Dict[str, Any]) -> CapillaryAPIClient:
    """Create and authenticate the Capillary API client."""
    logger.info("Initializing Capillary API client...")
    client = CapillaryAPIClient(
        host=config["host"],
        org_id=config["org_id"],
        username=config["username"],
        password=config["password"],
    )
    token = client.auth()
    if not token:
        logger.error("Authentication failed. Check credentials and network.")
        sys.exit(1)
    logger.info("Authentication successful.")
    return client


def get_all_programs(client: CapillaryAPIClient) -> List[Dict[str, Any]]:
    """Fetch all loyalty programs. Returns list of dicts with at least 'id' and 'name'."""
    data = safe_api_call("loyalty_programs_list", lambda: client.loyalty.get_loyalty_programs())
    if data is None:
        return []
    if isinstance(data, list):
        programs = data
    elif isinstance(data, dict):
        programs = data.get("programs", data.get("data", data.get("result", [])))
    else:
        programs = []
    if not isinstance(programs, list):
        programs = []
    # Normalize to dicts with id
    out: List[Dict[str, Any]] = []
    for p in programs:
        if isinstance(p, dict):
            pid = p.get("id") or p.get("programId")
            if pid is not None:
                out.append({"id": int(pid), "name": p.get("name", ""), **p})
    return out


# -----------------------------------------------------------------------------
# Utilities
# -----------------------------------------------------------------------------


def flatten_dict(
    d: Dict,
    parent_key: str = "",
    sep: str = "__",
) -> Dict[str, Any]:
    """Flatten a nested dict; lists are JSON-serialized."""
    items: List[tuple] = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        elif isinstance(v, list):
            items.append((new_key, json.dumps(v, ensure_ascii=False)))
        else:
            items.append((new_key, v))
    return dict(items)


def items_to_dataframe(items: List[Dict], api_name: str) -> pd.DataFrame:
    """Build a flattened DataFrame from a list of API item dicts."""
    if not items:
        logger.warning("No items returned for %s", api_name)
        return pd.DataFrame()
    flat = [flatten_dict(item) for item in items]
    df = pd.DataFrame(flat)
    logger.info("%s: %d rows × %d columns", api_name, len(df), len(df.columns))
    return df


def save_dataframe(df: pd.DataFrame, filename: str) -> None:
    """Write DataFrame to CSV in the configured output directory."""
    if df.empty:
        logger.warning("Skipping empty DataFrame: %s", filename)
        return
    data_dir = get_data_dir()
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, f"{filename}.csv")
    df.to_csv(path, index=False)
    logger.info("Saved: %s", path)


def safe_api_call(label: str, api_function: Callable[[], Any]) -> Any:
    """Call an API function and return unwrapped data; log errors and return None on failure."""
    try:
        resp = api_function()
        data = resp.data if hasattr(resp, "data") else resp
        logger.info("%s: ok", label)
        return data
    except APIError as e:
        logger.error("%s: %s", label, (e.message or str(e))[:200])
        return None
    except Exception as e:
        logger.error("%s: %s", label, str(e)[:200])
        return None


def get_total_from_response(resp: Any, keys: Optional[tuple] = None) -> Optional[int]:
    """Extract total count from API response if present (raw or under response/result/data/entity)."""
    keys = keys or TOTAL_COUNT_KEYS
    raw = getattr(resp, "raw", resp) if hasattr(resp, "raw") else resp
    if not isinstance(raw, dict):
        return None

    def find_total(obj: Dict) -> Optional[int]:
        for k in keys:
            if k in obj:
                v = obj[k]
                if isinstance(v, (int, float)) and v >= 0:
                    return int(v)
        return None

    total = find_total(raw)
    if total is not None:
        return total
    for key in ("response", "result", "data", "entity"):
        if key in raw and isinstance(raw[key], dict):
            total = find_total(raw[key])
            if total is not None:
                return total
    return None


def paginate_all(
    label: str,
    fetch_page: Callable[[int, int], Any],
    extract_items: Callable[[Any], List],
    page_size: int = 50,
    count_only: bool = False,
) -> List[Dict]:
    """
    Paginate through an endpoint: optionally show total from first response, then collect all items.
    """
    try:
        resp = fetch_page(0, page_size)
        data = resp.data if hasattr(resp, "data") else resp
        items = extract_items(data)
    except Exception as e:
        logger.exception("%s: first page failed: %s", label, e)
        return []

    total = get_total_from_response(resp)
    if total is not None:
        logger.info("%s: total %s items", label, f"{total:,}")
    else:
        logger.info("%s: total unknown (API does not return count)", label)

    if count_only:
        return []

    all_items: List[Dict] = list(items)
    page = 1
    logger.info("%s: page %d (+%d items, total so far: %d)", label, page, len(items), len(all_items))

    if len(items) < page_size:
        logger.info("%s: fetched %d total items", label, len(all_items))
        return all_items

    offset = page_size
    while True:
        page += 1
        try:
            resp = fetch_page(offset, page_size)
            data = resp.data if hasattr(resp, "data") else resp
            items = extract_items(data)
        except Exception as e:
            logger.warning("%s: page %d failed: %s", label, page, e)
            break
        if not items:
            break
        all_items.extend(items)
        logger.info("%s: page %d (+%d items, total so far: %d)", label, page, len(items), len(all_items))
        if len(items) < page_size:
            break
        offset += page_size

    logger.info("%s: fetched %d total items", label, len(all_items))
    return all_items


# -----------------------------------------------------------------------------
# Export functions
# -----------------------------------------------------------------------------


def export_campaigns(
    client: CapillaryAPIClient,
    count_only: bool = False,
    last_years: Optional[float] = None,
) -> None:
    """Export campaigns to CSV (API max 10 per page). Filtered to last N years when last_years set."""
    years = last_years if last_years is not None else _export_last_years
    logger.info("Exporting campaigns (last %.1f years)...", years)
    campaigns = paginate_all(
        label="campaigns",
        fetch_page=lambda off, lim: client.campaigns.list_campaigns(
            "", limit=min(lim, PAGE_SIZE_CAMPAIGNS), offset=off
        ),
        extract_items=lambda d: d.get("campaignsResponses", []) if isinstance(d, dict) else [],
        page_size=PAGE_SIZE_CAMPAIGNS,
        count_only=count_only,
    )
    if not campaigns:
        return
    filtered = [c for c in campaigns if _is_within_last_years(c, years)]
    if len(filtered) < len(campaigns):
        logger.info("Campaigns: filtered to last %.1f years: %d kept, %d excluded", years, len(filtered), len(campaigns) - len(filtered))
    if filtered:
        save_dataframe(items_to_dataframe(filtered, "campaigns"), "campaigns")


def export_audiences(
    client: CapillaryAPIClient,
    count_only: bool = False,
    last_years: Optional[float] = None,
) -> None:
    """Export audiences to CSV (IRIS API max 10 per page). Filtered to last N years when last_years set."""
    years = last_years if last_years is not None else _export_last_years
    logger.info("Exporting audiences (last %.1f years)...", years)
    audiences = paginate_all(
        label="audiences",
        fetch_page=lambda off, lim: client.campaigns.get_audiences(
            "", limit=min(lim, PAGE_SIZE_AUDIENCES), offset=off
        ),
        extract_items=lambda d: d if isinstance(d, list) else [],
        page_size=PAGE_SIZE_AUDIENCES,
        count_only=count_only,
    )
    if not audiences:
        return
    filtered = [a for a in audiences if _is_within_last_years(a, years)]
    if len(filtered) < len(audiences):
        logger.info("Audiences: filtered to last %.1f years: %d kept, %d excluded", years, len(filtered), len(audiences) - len(filtered))
    if filtered:
        save_dataframe(items_to_dataframe(filtered, "audiences"), "audiences")


def export_emf_promotions(
    client: CapillaryAPIClient,
    count_only: bool = False,
    last_years: Optional[float] = None,
) -> None:
    """Export EMF (loyalty) promotions to CSV. Filtered to last N years when last_years set."""
    years = last_years if last_years is not None else _export_last_years
    logger.info("Exporting EMF promotions (last %.1f years)...", years)
    items = paginate_all(
        label="emf_promotions",
        fetch_page=lambda off, lim: client.loyalty.list_promotions(limit=lim, offset=off),
        extract_items=lambda d: d if isinstance(d, list) else [],
        page_size=PAGE_SIZE_EMF_PROMOTIONS,
        count_only=count_only,
    )
    if not items:
        return
    filtered = [i for i in items if _is_within_last_years(i, years)]
    if len(filtered) < len(items):
        logger.info("EMF promotions: filtered to last %.1f years: %d kept, %d excluded", years, len(filtered), len(items) - len(filtered))
    if filtered:
        save_dataframe(items_to_dataframe(filtered, "emf_promotions"), "emf_promotions")


def export_cart_promotions(
    client: CapillaryAPIClient,
    count_only: bool = False,
    last_years: Optional[float] = None,
) -> None:
    """Export cart promotions / gift vouchers to CSV. Filtered to last N years when last_years set."""
    years = last_years if last_years is not None else _export_last_years
    logger.info("Exporting cart promotions (last %.1f years)...", years)

    def extract(d: Any) -> List:
        if isinstance(d, list):
            return d
        if isinstance(d, dict):
            return d.get("data", d.get("result", []))
        return []

    items = paginate_all(
        label="cart_promotions",
        fetch_page=lambda off, lim: client.promotion.get_cart_promo_or_gift_voucher_by_name(
            limit=lim, offset=off
        ),
        extract_items=extract,
        page_size=PAGE_SIZE_CART_PROMOTIONS,
        count_only=count_only,
    )
    if not items:
        return
    filtered = [i for i in items if _is_within_last_years(i, years)]
    if len(filtered) < len(items):
        logger.info("Cart promotions: filtered to last %.1f years: %d kept, %d excluded", years, len(filtered), len(items) - len(filtered))
    if filtered:
        save_dataframe(items_to_dataframe(filtered, "cart_promotions"), "cart_promotions")


def export_coupon_series(
    client: CapillaryAPIClient,
    count_only: bool = False,
    last_years: Optional[float] = None,
) -> None:
    """Export coupon series to CSV. Filtered to last N years when last_years set."""
    years = last_years if last_years is not None else _export_last_years
    logger.info("Exporting coupon series (last %.1f years)...", years)

    def extract(d: Any) -> List:
        if isinstance(d, list):
            return d
        if isinstance(d, dict):
            return d.get("data", d.get("result", []))
        return []

    items = paginate_all(
        label="coupon_series",
        fetch_page=lambda off, lim: client.coupon.list_coupon_series(limit=lim, offset=off),
        extract_items=extract,
        page_size=PAGE_SIZE_COUPON_SERIES,
        count_only=count_only,
    )
    if not items:
        return
    filtered = [i for i in items if _is_within_last_years(i, years)]
    if len(filtered) < len(items):
        logger.info("Coupon series: filtered to last %.1f years: %d kept, %d excluded", years, len(filtered), len(items) - len(filtered))
    if filtered:
        save_dataframe(items_to_dataframe(filtered, "coupon_series"), "coupon_series")


def export_target_groups(
    client: CapillaryAPIClient,
    count_only: bool = False,
    last_years: Optional[float] = None,
) -> None:
    """Export target groups to CSV (deduplicated by targetGroupId). Filtered to last N years when last_years set."""
    years = last_years if last_years is not None else _export_last_years
    logger.info("Exporting target groups (last %.1f years)...", years)
    raw_list = paginate_all(
        label="target_groups",
        fetch_page=lambda off, lim: client.org_settings.get_all_target_groups(
            limit=lim, offset=off
        ),
        extract_items=lambda d: d.get("targets", []) if isinstance(d, dict) else [],
        page_size=PAGE_SIZE_TARGET_GROUPS,
        count_only=count_only,
    )
    if not raw_list:
        return
    seen: set = set()
    items: List[Dict] = []
    for tg in raw_list:
        gid = tg.get("targetGroupId")
        if gid and gid not in seen:
            seen.add(gid)
            items.append(tg)
    logger.info("Target groups: %d raw → %d unique", len(raw_list), len(items))
    filtered = [tg for tg in items if _is_within_last_years(tg, years)]
    if len(filtered) < len(items):
        logger.info("Target groups: filtered to last %.1f years: %d kept, %d excluded", years, len(filtered), len(items) - len(filtered))
    if filtered:
        save_dataframe(items_to_dataframe(filtered, "target_groups"), "target_groups")


def _to_list(x: Any) -> List:
    return [x] if not isinstance(x, list) else x


def export_static_configs_per_program(
    client: CapillaryAPIClient,
    program_id: int,
) -> None:
    """Export program-scoped config: loyalty program detail, tiers, partner programs, event types."""
    logger.info("Exporting static config for program_id=%s", program_id)

    lp = safe_api_call("loyalty_program", lambda: client.loyalty.get_loyalty_program_by_id(program_id))
    if lp:
        save_dataframe(items_to_dataframe([lp], "loyalty_program"), "loyalty_program")

    tiers = safe_api_call("tiers", lambda: client.loyalty.get_all_tiers_by_lp_id(program_id))
    if tiers:
        save_dataframe(items_to_dataframe(_to_list(tiers), "tiers"), "tiers")

    partners = safe_api_call(
        "partner_programs",
        lambda: client.loyalty.get_all_partner_programs_by_lp_id(program_id),
    )
    if partners:
        save_dataframe(items_to_dataframe(_to_list(partners), "partner_programs"), "partner_programs")

    events = safe_api_call("event_types", lambda: client.loyalty.get_event_types(program_id))
    if events:
        save_dataframe(items_to_dataframe(_to_list(events), "event_types"), "event_types")


def export_static_configs_org_level(client: CapillaryAPIClient) -> None:
    """Export org-level static config: reward/cart custom fields, audience filters."""
    logger.info("Exporting org-level static configurations...")

    rcf = safe_api_call("reward_custom_fields", lambda: client.reward.get_custom_fields())
    if rcf:
        save_dataframe(items_to_dataframe(_to_list(rcf), "reward_custom_fields"), "reward_custom_fields")

    ccf = safe_api_call(
        "cart_promotion_custom_fields",
        lambda: client.cart_promotion.get_custom_fields_for_cart_promotion(),
    )
    if ccf:
        save_dataframe(
            items_to_dataframe(_to_list(ccf), "cart_promotion_custom_fields"),
            "cart_promotion_custom_fields",
        )

    af = safe_api_call("audience_filters", lambda: client._get("/arya/api/v1/nfs/filters/"))
    if af:
        save_dataframe(items_to_dataframe(_to_list(af), "audience_filters"), "audience_filters")


def export_static_configs(
    client: CapillaryAPIClient,
    program_id: int,
) -> None:
    """Export all static configs for a single program (per-program + org-level)."""
    export_static_configs_per_program(client, program_id)
    export_static_configs_org_level(client)


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------


def main() -> None:
    """Run the full export or count-only mode."""
    global _output_dir, _export_last_years

    parser = argparse.ArgumentParser(
        description="Export Capillary configuration data to CSV (last N years).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--output-dir",
        default=os.getenv("CAPILLARY_EXPORT_OUTPUT_DIR", ""),
        metavar="DIR",
        help="Output directory for CSV files (default: ./output/api_data)",
    )
    parser.add_argument(
        "--years",
        type=float,
        default=None,
        metavar="N",
        help="Only include config items from the last N years (default: 1 or CAPILLARY_EXPORT_LAST_YEARS)",
    )
    parser.add_argument(
        "--count-only",
        action="store_true",
        help="Only fetch and print total counts; do not download or save data",
    )
    parser.add_argument(
        "--program-id",
        type=int,
        default=None,
        metavar="ID",
        help="Loyalty program ID (overrides CAPILLARY_PROGRAM_ID)",
    )
    parser.add_argument(
        "--all-programs",
        action="store_true",
        help="Fetch all loyalty programs and export data for each (org-level data once, then per-program in program_<id>/ subdirs)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Verbose (DEBUG) logging",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    base_output_dir = args.output_dir.strip() or DEFAULT_OUTPUT_DIR
    _output_dir = base_output_dir
    if args.years is not None:
        _export_last_years = args.years
    else:
        try:
            env_years = os.getenv("CAPILLARY_EXPORT_LAST_YEARS", "").strip()
            _export_last_years = float(env_years) if env_years else DEFAULT_EXPORT_LAST_YEARS
        except ValueError:
            _export_last_years = DEFAULT_EXPORT_LAST_YEARS
    logger.info("Export window: last %.1f years (config items with dates outside this are excluded)", _export_last_years)

    config = load_config(
        program_id_override=args.program_id,
        require_program_id=not args.all_programs,
    )
    client = initialize_client(config)

    if args.count_only:
        logger.info("Count-only mode: totals will be printed; no data saved.")
    else:
        os.makedirs(base_output_dir, exist_ok=True)

    if args.all_programs:
        programs = get_all_programs(client)
        if not programs:
            logger.error("No loyalty programs returned. Check API access.")
            sys.exit(1)
        logger.info("Found %d loyalty program(s).", len(programs))
        if not args.count_only:
            programs_df = pd.DataFrame(
                [{"id": p["id"], "name": p.get("name", "")} for p in programs]
            )
            save_dataframe(programs_df, "programs")
            export_static_configs_org_level(client)
        elif programs:
            for p in programs:
                logger.info("  program_id=%s name=%s", p["id"], p.get("name", ""))

        export_campaigns(client, count_only=args.count_only)
        export_audiences(client, count_only=args.count_only)
        export_emf_promotions(client, count_only=args.count_only)
        export_cart_promotions(client, count_only=args.count_only)
        export_coupon_series(client, count_only=args.count_only)
        export_target_groups(client, count_only=args.count_only)

        if not args.count_only:
            for prog in programs:
                pid = prog["id"]
                name = prog.get("name", "")
                program_subdir = os.path.join(base_output_dir, f"program_{pid}")
                _output_dir = program_subdir
                os.makedirs(program_subdir, exist_ok=True)
                logger.info("Exporting program %s (%s)", pid, name or "(no name)")
                export_static_configs_per_program(client, pid)
            _output_dir = base_output_dir
    else:
        export_campaigns(client, count_only=args.count_only)
        export_audiences(client, count_only=args.count_only)
        export_emf_promotions(client, count_only=args.count_only)
        export_cart_promotions(client, count_only=args.count_only)
        export_coupon_series(client, count_only=args.count_only)
        export_target_groups(client, count_only=args.count_only)
        if not args.count_only:
            export_static_configs(client, config["program_id"])

    if args.count_only:
        logger.info("Count-only run complete. No files written.")
    else:
        logger.info("Export complete. Output: %s", base_output_dir)
        if os.path.isdir(base_output_dir):
            for f in sorted(f for f in os.listdir(base_output_dir) if f.endswith(".csv")):
                path = os.path.join(base_output_dir, f)
                logger.info("  %s (%s bytes)", f, os.path.getsize(path))
            for d in sorted(os.listdir(base_output_dir)):
                sub = os.path.join(base_output_dir, d)
                if os.path.isdir(sub) and d.startswith("program_"):
                    logger.info("  %s/ (%s CSV files)", d, len([x for x in os.listdir(sub) if x.endswith(".csv")]))


if __name__ == "__main__":
    main()
