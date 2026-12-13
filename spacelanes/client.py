"""Zero-dependency HTTP client for the SpaceLanes Neutral Orbital Clearinghouse API."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

DEFAULT_BASE_URL = "https://www.spacelanes.com"


class SpaceLanesError(RuntimeError):
    """Raised when the SpaceLanes API returns an HTTP or JSON-RPC error."""

    def __init__(self, message: str, status_code: int | None = None, payload: Any = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class SpaceLanesClient:
    """Synchronous zero-dependency client for SpaceLanes — The Orbital Debris Clearinghouse (v5.5 REST & 46-tool MCP API)."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        api_key: str | None = None,
        timeout: float = 30.0,
        user_agent: str = "spacelanes-python-sdk/5.5.0",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = float(timeout)
        self.user_agent = user_agent

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = {
            "Accept": "application/json",
            "User-Agent": self.user_agent,
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "ignore")
            try:
                err_payload = json.loads(raw)
                detail = err_payload.get("detail") or raw
            except Exception:
                err_payload = raw
                detail = raw
            raise SpaceLanesError(f"HTTP {exc.code} calling {path}: {detail}", exc.code, err_payload) from exc
        except urllib.error.URLError as exc:
            raise SpaceLanesError(f"Network error calling {url}: {exc.reason}") from exc

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/health")

    def underwriter_sample_audits(self, fleet_slug: str | None = None) -> dict[str, Any]:
        """Fetch live Ed25519 + RFC 6962 Merkle signed Broker Sample Audit Packs."""
        if fleet_slug and fleet_slug != "all":
            return self._request("GET", f"/api/v1/underwriting/sample-audits/{urllib.parse.quote(fleet_slug)}")
        return self._request("GET", "/api/v1/underwriting/sample-audits")

    def audit_fleet(
        self,
        operator_name: str,
        norad_ids: list[int],
        *,
        horizon_hours: float = 24.0,
        rf_site_name: str = "Green Bank Telescope (US NRQZ)",
        observatory_name: str = "Vera C. Rubin Observatory (Cerro Pachon, Chile)",
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/fleet/readiness-audit",
            {
                "operator_name": operator_name,
                "norad_ids": [int(n) for n in norad_ids[:25]],
                "horizon_hours": horizon_hours,
                "rf_site_name": rf_site_name,
                "observatory_name": observatory_name,
            },
        )

    def screen_fleet(
        self,
        norad_ids: list[int],
        *,
        debris_groups: list[str] | None = None,
        horizon_hours: float = 24.0,
        max_miss_km: float = 25.0,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/radar/fleet-screen",
            {
                "norad_ids": [int(n) for n in norad_ids[:50]],
                "debris_groups": debris_groups
                or ["fengyun-1c-debris", "cosmos-2251-debris", "iridium-33-debris", "cosmos-1408-debris"],
                "horizon_hours": horizon_hours,
                "max_miss_km": max_miss_km,
            },
        )

    def analyze_cdm(self, raw_cdm: str) -> dict[str, Any]:
        return self._request("POST", "/api/v1/cdm/analyze", {"raw_cdm": raw_cdm})

    def ingest_cdm_batch(
        self,
        operator_name: str,
        *,
        source: str = "spacetrack_cdm_public",
        cdm_items: list[Any] | None = None,
        raw_batch_text: str | None = None,
        auto_open_rooms: bool = True,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/connectors/spacetrack-tracss/ingest",
            {
                "operator_name": operator_name,
                "source": source,
                "cdm_items": cdm_items,
                "raw_batch_text": raw_batch_text,
                "auto_open_rooms": auto_open_rooms,
            },
        )

    def lookup_conops(self, norad_id: int) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/conops/route/{int(norad_id)}")

    def preflight_burn(
        self,
        norad_id: int,
        delta_v_m_s: float,
        burn_direction: str = "PROGRADE",
        lead_hours: float = 12.0,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/consolidation/preflight-burn",
            {
                "norad_id": int(norad_id),
                "delta_v_m_s": float(delta_v_m_s),
                "burn_direction": burn_direction,
                "lead_hours": float(lead_hours),
            },
        )

    def station_protection_pledge(
        self,
        station_name: str,
        operator_organization: str,
        *,
        orbit_altitude_km: float = 420.0,
        inclination_deg: float = 51.6,
        norad_id: int | None = None,
        conops_email: str = "flight-safety@station-operator.example",
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/partners/station-protection-pledge",
            {
                "station_name": station_name,
                "operator_organization": operator_organization,
                "orbit_altitude_km": orbit_altitude_km,
                "inclination_deg": inclination_deg,
                "norad_id": norad_id,
                "conops_email": conops_email,
            },
        )


    def pipeline_health(self) -> dict[str, Any]:
        """Fetch live 12-pipeline telemetry freshness audit (CelesTrak, Planet Direct, NASA JSC ISS, SWPC, LL2, JPL)."""
        return self._request("GET", "/api/v1/pipelines/health")

    def watchouts(self, operator: str | None = None, limit: int = 25) -> dict[str, Any]:
        """Fetch live operator-grouped Watch-Out Alerts across active satellites."""
        params: dict[str, Any] = {"limit": int(limit)}
        if operator:
            params["operator"] = operator
        return self._request("GET", f"/api/v1/watchouts?{urllib.parse.urlencode(params)}")

    def foster_pc(
        self,
        *,
        miss_x_m: float = 220.0,
        miss_y_m: float = 140.0,
        sigma_x_m: float = 650.0,
        sigma_y_m: float = 180.0,
        rho_xy: float = 0.25,
        hbr_m: float = 20.0,
    ) -> dict[str, Any]:
        """Compute exact NASA CARA Foster-Alfano 2D B-plane Pc and Alfano (2005) Pc_max dilution bound."""
        qs = urllib.parse.urlencode({
            "miss_x_m": miss_x_m,
            "miss_y_m": miss_y_m,
            "sigma_x_m": sigma_x_m,
            "sigma_y_m": sigma_y_m,
            "rho_xy": rho_xy,
            "hbr_m": hbr_m,
        })
        return self._request("GET", f"/api/v1/physics/foster-pc?{qs}")

    def escrow_network_stats(self, limit: int = 12) -> dict[str, Any]:
        """Fetch anonymized network telemetry for the Private Operator Blind Ephemeris Escrow Vault."""
        return self._request("GET", f"/api/v1/escrow/network-stats?limit={int(limit)}")

    def deposit_blind_escrow(
        self,
        *,
        operator_name: str = "Confidential Satellite Operator",
        raw_ephemeris: str | None = None,
        use_sample: bool = False,
        sample_norad_id: int | None = None,
        disclosure_mode: str = "ZERO_KNOWLEDGE_BLIND",
        ttl_hours: int = 72,
        screen_threshold_km: float = 25.0,
        hbr_m: float = 20.0,
        auto_open_rooms: bool = True,
    ) -> dict[str, Any]:
        """Seal a private CCSDS OEM / TraCSS OCM trajectory in the Blind Escrow Vault and screen pairwise."""
        return self._request(
            "POST",
            "/api/v1/escrow/deposit",
            {
                "operator_name": operator_name,
                "raw_ephemeris": raw_ephemeris,
                "use_sample": use_sample,
                "sample_norad_id": sample_norad_id,
                "disclosure_mode": disclosure_mode,
                "ttl_hours": int(ttl_hours),
                "screen_threshold_km": float(screen_threshold_km),
                "hbr_m": float(hbr_m),
                "auto_open_rooms": bool(auto_open_rooms),
            },
        )

    def custom_underwriting_certificate(
        self,
        *,
        operator_name: str = "Commercial Orbital Fleet",
        operator_query: str | None = None,
        norad_ids: list[int] | None = None,
        insured_value_per_sat_usd_m: float = 25.0,
        coverage_years: int = 1,
        max_sampled_sats: int = 10,
    ) -> dict[str, Any]:
        """Generate a live Ed25519 + Merkle signed Lloyd's Underwriting Risk Certificate for any fleet."""
        return self._request(
            "POST",
            "/api/v1/underwriting/custom-certificate",
            {
                "operator_name": operator_name,
                "operator_query": operator_query,
                "norad_ids": norad_ids,
                "insured_value_per_sat_usd_m": float(insured_value_per_sat_usd_m),
                "coverage_years": int(coverage_years),
                "max_sampled_sats": int(max_sampled_sats),
            },
        )


    def truth_ledger(self, limit: int = 20) -> dict[str, Any]:
        """Fetch SpaceLanes Longitudinal Orbital Truth Ledger summary & empirical constellation stability leaderboard."""
        return self._request("GET", f"/api/v1/ledger/summary?limit={int(limit)}")

    def weekly_report(self) -> dict[str, Any]:
        """Fetch the live publishable Weekly SpaceLanes Orbital Traffic & Reliability Report (Markdown + JSON)."""
        return self._request("GET", "/api/v1/ledger/weekly-report")

    def fcc_odmp(
        self,
        *,
        operator_name: str = "Commercial Satellite Operator",
        mission_name: str = "LEO Mission 1",
        satellite_count: int = 1,
        deployment_altitude_km: float = 525.0,
        inclination_deg: float = 97.5,
        dry_mass_kg: float = 120.0,
        cross_section_m2: float = 1.8,
        has_active_propulsion: bool = True,
        demisable_materials_pct: float = 94.0,
    ) -> dict[str, Any]:
        """Generate a filing-ready, Ed25519-signed FCC 47 CFR 25.114(d)(14) 5-Year ODMP Compliance Exhibit."""
        return self._request(
            "POST",
            "/api/v1/compliance/fcc-odmp",
            {
                "operator_name": operator_name,
                "mission_name": mission_name,
                "satellite_count": int(satellite_count),
                "deployment_altitude_km": float(deployment_altitude_km),
                "inclination_deg": float(inclination_deg),
                "dry_mass_kg": float(dry_mass_kg),
                "cross_section_m2": float(cross_section_m2),
                "has_active_propulsion": bool(has_active_propulsion),
                "demisable_materials_pct": float(demisable_materials_pct),
            },
        )

    def billing_plans(self) -> dict[str, Any]:
        """Return SpaceLanes LLC commercial compliance & underwriting plans."""
        return self._request("GET", "/api/v1/billing/plans")

    def mcp_rpc(self, method: str, params: dict[str, Any] | None = None, req_id: Any = 1) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/mcp",
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "method": method,
                "params": params or {},
            },
        )

    def call_mcp_tool(self, tool_name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        resp = self.mcp_rpc("tools/call", {"name": tool_name, "arguments": arguments or {}})
        if "error" in resp:
            raise SpaceLanesError(f"MCP error: {resp['error']}", payload=resp)
        result = resp.get("result") or {}
        if result.get("isError"):
            raise SpaceLanesError(f"MCP tool {tool_name} failed: {result.get('content')}", payload=result)
        return result.get("structuredContent") or result
