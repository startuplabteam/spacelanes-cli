"""SpaceLanes Command-Line Interface (`spacelanes`)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .client import DEFAULT_BASE_URL, SpaceLanesClient
from .mcp_stdio import run_stdio_bridge
from .spacetrack_bridge import SpaceTrackLocalSidecar


def _parse_norads(raw: str) -> list[int]:
    return [int(x.strip()) for x in raw.replace(" ", ",").split(",") if x.strip().isdigit()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="spacelanes",
        description="SpaceLanes — The Orbital Debris Clearinghouse CLI, Blind Escrow, Lloyd's Underwriting, Space-Track/TraCSS sidecar & 46-tool MCP bridge.",
    )
    parser.add_argument("--version", action="version", version=f"spacelanes {__version__}")
    parser.add_argument("--base-url", default=os.environ.get("SPACELANES_BASE_URL", DEFAULT_BASE_URL))
    parser.add_argument("--api-key", default=os.environ.get("SPACELANES_API_KEY"))

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("health", help="Verify SpaceLanes clearinghouse API health")

    p_audit = sub.add_parser("audit", help="Run 4-Domain Multi-Orbit Fleet Readiness Audit (Ed25519 signed)")
    p_audit.add_argument("--operator", default="Commercial Orbital Fleet")
    p_audit.add_argument("--norads", required=True, help="Comma-separated NORAD IDs (up to 25)")

    p_conops = sub.add_parser("conops", help="Lookup NORAD-to-CONOPS reachability route ('WHOIS of Space')")
    p_conops.add_argument("norad_id", type=int)

    p_cdm = sub.add_parser("cdm-triage", help="Ingest Space-Track / NOAA TraCSS / CCSDS CDM file or live sample")
    p_cdm.add_argument("--operator", default="Commercial Flight Dynamics")
    p_cdm.add_argument("--file", help="Path to Space-Track JSON, TraCSS JSON, or CCSDS KVN/XML batch")
    p_cdm.add_argument("--source", choices=["spacetrack_cdm_public", "tracss_spec002", "ccsds_batch"], default="spacetrack_cdm_public")
    p_cdm.add_argument("--auto-rooms", action="store_true", help="Auto-open magic-invite Coordination Rooms for red/yellow events")

    p_st = sub.add_parser("spacetrack-sync", help="VPC-private Space-Track.org poll -> SpaceLanes CDM triage")
    p_st.add_argument("--operator", default="Commercial Flight Dynamics")
    p_st.add_argument("--norads", default="", help="Optional comma-separated NORAD IDs")
    p_st.add_argument("--min-pc", type=float, default=1e-6)
    p_st.add_argument("--expanded", action="store_true", help="Use operator expandedspacedata/cdm class")
    p_st.add_argument("--auto-rooms", action="store_true")

    p_uw = sub.add_parser("underwriter-samples", help="Fetch live Ed25519 signed Broker Sample Audit Packs (Planet, Spire, ICEYE)")
    p_uw.add_argument("--fleet", choices=["all", "planet-labs", "spire-global", "iceye-sar"], default="all")

    sub.add_parser("pipelines", help="Check live 12-pipeline telemetry freshness audit (CelesTrak, Planet Direct, ISS, SWPC)")

    p_wo = sub.add_parser("watchouts", help="Fetch live operator-grouped Watch-Out Alerts")
    p_wo.add_argument("--operator", default=None, help="Optional operator prefix or NORAD ID filter")
    p_wo.add_argument("--limit", type=int, default=20)

    p_fp = sub.add_parser("foster-pc", help="Compute exact NASA CARA Foster-Alfano 2D B-plane Pc & Alfano Pc_max")
    p_fp.add_argument("--miss-x", type=float, default=220.0)
    p_fp.add_argument("--miss-y", type=float, default=140.0)
    p_fp.add_argument("--sigma-x", type=float, default=650.0)
    p_fp.add_argument("--sigma-y", type=float, default=180.0)
    p_fp.add_argument("--rho", type=float, default=0.25)
    p_fp.add_argument("--hbr", type=float, default=20.0)

    sub.add_parser("escrow-stats", help="Inspect anonymized Blind Ephemeris Escrow Network telemetry")

    p_uwc = sub.add_parser("underwrite", help="Generate live Ed25519-signed Lloyd's Underwriting Risk Certificate for any fleet")
    p_uwc.add_argument("--operator", default="Commercial Orbital Fleet")
    p_uwc.add_argument("--query", default=None, help="Fleet/operator prefix (e.g. CAPELLA, BLACKSKY, IRIDIUM, ONEWEB)")
    p_uwc.add_argument("--norads", default="", help="Optional comma-separated NORAD IDs")
    p_uwc.add_argument("--insured-value-m", type=float, default=25.0)
    p_uwc.add_argument("--years", type=int, default=1)

    sub.add_parser("ledger", help="Fetch Longitudinal Orbital Truth Ledger & constellation stability leaderboard")
    sub.add_parser("weekly-report", help="Print publishable Weekly Orbital Traffic & Reliability Report (Markdown)")
    p_fcc = sub.add_parser("fcc-odmp", help="Generate filing-ready FCC 47 CFR 25.114 5-Year ODMP Exhibit (Ed25519 signed)")
    p_fcc.add_argument("--operator", default="Commercial Satellite Operator")
    p_fcc.add_argument("--mission", default="LEO Mission 1")
    p_fcc.add_argument("--sats", type=int, default=1)
    p_fcc.add_argument("--alt-km", type=float, default=525.0)
    p_fcc.add_argument("--mass-kg", type=float, default=120.0)
    p_fcc.add_argument("--area-m2", type=float, default=1.8)
    p_fcc.add_argument("--no-propulsion", action="store_true")
    sub.add_parser("pricing", help="View SpaceLanes commercial FCC ODMP & Underwriter Surveillance plans")
    sub.add_parser("mcp", help="Run stdio JSON-RPC 2.0 MCP server bridging all 46 SpaceLanes orbital tools")

    args = parser.parse_args(argv)
    client = SpaceLanesClient(base_url=args.base_url, api_key=args.api_key)

    if args.command == "health":
        print(json.dumps(client.health(), indent=2))
        return 0

    if args.command == "audit":
        out = client.audit_fleet(args.operator, _parse_norads(args.norads))
        print(json.dumps(out, indent=2))
        return 0

    if args.command == "conops":
        print(json.dumps(client.lookup_conops(args.norad_id), indent=2))
        return 0

    if args.command == "cdm-triage":
        raw_text = Path(args.file).read_text(encoding="utf-8") if args.file else None
        out = client.ingest_cdm_batch(
            operator_name=args.operator,
            source=args.source,
            raw_batch_text=raw_text,
            auto_open_rooms=bool(args.auto_rooms),
        )
        print(json.dumps(out, indent=2))
        return 0

    if args.command == "spacetrack-sync":
        user = os.environ.get("SPACETRACK_USER", "").strip()
        pwd = os.environ.get("SPACETRACK_PASS", "").strip()
        if not user or not pwd:
            print("Error: set SPACETRACK_USER and SPACETRACK_PASS in your local environment.", file=sys.stderr)
            return 2
        sidecar = SpaceTrackLocalSidecar(user, pwd, spacelanes_client=client)
        out = sidecar.sync_to_spacelanes(
            args.operator,
            norad_ids=_parse_norads(args.norads) or None,
            min_pc=args.min_pc,
            use_operator_expanded=bool(args.expanded),
            auto_open_rooms=bool(args.auto_rooms),
        )
        print(json.dumps(out, indent=2))
        return 0

    if args.command == "underwriter-samples":
        print(json.dumps(client.underwriter_sample_audits(args.fleet), indent=2))
        return 0

    if args.command == "pipelines":
        print(json.dumps(client.pipeline_health(), indent=2))
        return 0

    if args.command == "watchouts":
        print(json.dumps(client.watchouts(operator=args.operator, limit=args.limit), indent=2))
        return 0

    if args.command == "foster-pc":
        print(json.dumps(client.foster_pc(
            miss_x_m=args.miss_x,
            miss_y_m=args.miss_y,
            sigma_x_m=args.sigma_x,
            sigma_y_m=args.sigma_y,
            rho_xy=args.rho,
            hbr_m=args.hbr,
        ), indent=2))
        return 0

    if args.command == "escrow-stats":
        print(json.dumps(client.escrow_network_stats(), indent=2))
        return 0

    if args.command == "underwrite":
        nids = _parse_norads(args.norads) or None
        print(json.dumps(client.custom_underwriting_certificate(
            operator_name=args.operator,
            operator_query=args.query,
            norad_ids=nids,
            insured_value_per_sat_usd_m=args.insured_value_m,
            coverage_years=args.years,
        ), indent=2))
        return 0

    if args.command == "ledger":
        print(json.dumps(client.truth_ledger(), indent=2))
        return 0
    if args.command == "weekly-report":
        print(client.weekly_report().get("markdown", ""))
        return 0
    if args.command == "fcc-odmp":
        print(json.dumps(client.fcc_odmp(
            operator_name=args.operator,
            mission_name=args.mission,
            satellite_count=args.sats,
            deployment_altitude_km=args.alt_km,
            dry_mass_kg=args.mass_kg,
            cross_section_m2=args.area_m2,
            has_active_propulsion=not bool(args.no_propulsion),
        ), indent=2))
        return 0
    if args.command == "pricing":
        print(json.dumps(client.billing_plans(), indent=2))
        return 0
    if args.command == "mcp":
        return run_stdio_bridge(client)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
