# `spacelanes` — Orbital Debris Clearinghouse SDK, CLI, Space-Track VPC Sidecar & 46-Tool MCP Server

[![PyPI version](https://img.shields.io/pypi/v/spacelanes.svg)](https://pypi.org/project/spacelanes/)
[![License: MIT](https://img.shields.io/badge/License-MIT-emerald.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org)
[![MCP Tools](https://img.shields.io/badge/MCP_Tools-46_Free_Zero--Auth-06b6d4.svg)](https://www.spacelanes.com/developers)

Official open-source, **zero-dependency** Python 3.9+ SDK, CLI, VPC-private **Space-Track.org / NOAA TraCSS CDM bridge**, and **46-tool Model Context Protocol (MCP) server** for **[SpaceLanes — The Orbital Debris Clearinghouse](https://www.spacelanes.com)** (`SpaceLanes LLC`).

All **46 orbital MCP tools** and public clearinghouse telemetry endpoints work with **zero API key** and **zero third-party Python dependencies** (`dependencies = []`).

## What You Can Do With `spacelanes`

- **Live Multi-Orbit Conjunction & Pipeline Telemetry** — Screen 16,900+ active satellites and debris across 12 live federal/commercial pipelines (CelesTrak SOCRATES & GP catalogs, NASA ISS OEM, Planet Direct Ephemeris, NOAA SWPC Kp/F10.7 space weather, USGS, aviation NOTAMs).
- **Exact NASA CARA Foster-Alfano 2D B-Plane $P_c$ & Alfano $P_{c,\max}$** — Run deterministic conjunction collision probability physics directly from CLI or AI agents.
- **Blind Ephemeris Escrow Network (`/escrow`)** — Deposit encrypted operator ephemerides for confidential pairwise screening without exposing raw state vectors to competitors; auto-mint zero-login Bilateral Coordination Rooms.
- **Lloyd's Space Underwriting Certificates (`/underwriting`)** — Generate Ed25519 + RFC 3161 TSA + RFC 6962 Merkle signed fleet risk certificates with actuarial basis-point pricing.
- **FCC 47 CFR § 25.114 5-Year ODMP Filing Packs (`/fcc-compliance`)** — Compute King-Hele solar-cycle post-mission disposal compliance, NASA-STD-8719.14 human casualty risk (`<1:10,000`), and live `±35 km` orbital shell collision budgets.
- **Longitudinal Orbital Truth Ledger (`/ledger`)** — Track 6-hourly cryptographically signed constellation stability & maneuver responsiveness benchmarks.
- **10 U.S.C. § 2274 Compliant VPC Sidecar** — Keep Space-Track.org / TraCSS credentials strictly inside your own VPC (`~300` lines of pure Python stdlib `urllib`/`json`/`argparse` — auditable in 2 minutes).

## Installation

```bash
pip install spacelanes
```

Or install directly from source:

```bash
pip install git+https://github.com/startuplabteam/spacelanes-cli.git
```

## Connect to Claude Desktop, Cursor, or Windsurf (46 Free MCP Tools)

### Option A — Local stdio MCP Bridge (`pip install spacelanes`)

Add to your `claude_desktop_config.json`, Cursor `.cursor/mcp.json`, or Windsurf MCP config:

```json
{
  "mcpServers": {
    "spacelanes": {
      "command": "spacelanes",
      "args": ["mcp"]
    }
  }
}
```

### Option B — Direct Remote Streamable HTTP MCP (No Install Needed)

Point any MCP client that supports Streamable HTTP directly to:

```text
https://www.spacelanes.com/api/v1/mcp
```

## CLI Quickstart

```bash
# 1. Inspect live 12-pipeline telemetry freshness (CelesTrak, ISS OEM, Planet Direct, SWPC)
spacelanes pipelines

# 2. Fetch live operator-grouped Watch-Out Alerts
spacelanes watchouts --operator PLANET --limit 10

# 3. Compute exact NASA CARA Foster-Alfano 2D B-plane Pc & Alfano Pc_max
spacelanes foster-pc --miss-x 220 --miss-y 140 --sigma-x 650 --sigma-y 180 --rho 0.25 --hbr 20

# 4. Generate a signed Lloyd's Underwriting Fleet Risk Certificate
spacelanes underwrite --operator "Capella Space" --query CAPELLA --insured-value-m 25

# 5. Generate a filing-ready FCC 47 CFR § 25.114 5-Year ODMP Exhibit (Ed25519 signed)
spacelanes fcc-odmp --operator "Apex EO" --mission "Apex-1" --sats 12 --alt-km 525 --mass-kg 120 --area-m2 1.8

# 6. Query the Blind Ephemeris Escrow Network & Longitudinal Orbital Truth Ledger
spacelanes escrow-stats
spacelanes ledger
spacelanes weekly-report

# 7. Run a VPC-private Space-Track.org CDM poll -> SpaceLanes 7-check CCSDS triage
export SPACETRACK_USER="ops@yourcompany.com"
export SPACETRACK_PASS="your-spacetrack-password"
spacelanes spacetrack-sync --operator "Your Flight Dynamics" --norads 49143,39084 --auto-rooms
```

## Python SDK Quickstart

```python
from spacelanes import SpaceLanesClient

client = SpaceLanesClient()

# Live Foster-Alfano 2D collision probability
pc = client.foster_pc(miss_x_m=220, miss_y_m=140, sigma_x_m=650, sigma_y_m=180, rho=0.25, hbr_m=20)
print(pc)

# Live signed fleet underwriting certificate
cert = client.custom_underwriting_certificate(operator_query="CAPELLA", insured_value_per_sat_usd_m=25.0)
print(cert["certificate_id"], cert["ed25519_signature"]["key_id"])
```

## Live Web Surfaces

| Surface | URL |
|---|---|
| Live Orbital Ops Console | https://www.spacelanes.com/ops |
| Blind Ephemeris Escrow Network | https://www.spacelanes.com/escrow |
| Lloyd's Underwriting Deal Room | https://www.spacelanes.com/underwriting |
| FCC 5-Year ODMP Compliance Pack | https://www.spacelanes.com/fcc-compliance |
| Longitudinal Orbital Truth Ledger | https://www.spacelanes.com/ledger |
| Developer API & 46-Tool MCP Docs | https://www.spacelanes.com/developers |
| Commercial SLA & Plans | https://www.spacelanes.com/pricing |

## Security & Cryptographic Verification

- Every issued clearinghouse certificate, ODMP filing pack, and Truth Ledger snapshot is signed with SpaceLanes' **Ed25519** public key (`https://www.spacelanes.com/.well-known/jwks.json`), anchored in an append-only **RFC 6962 Merkle Tree**, and timestamped via **DigiCert RFC 3161 TSA**.
- Zero third-party Python dependencies (`dependencies = []`) — verify every line in `spacelanes/`.

## License

MIT License — Copyright (c) 2026 **SpaceLanes LLC**. See [LICENSE](LICENSE).
