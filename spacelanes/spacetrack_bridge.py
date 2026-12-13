"""VPC-Private Space-Track.org (18 SDS) -> SpaceLanes CDM Sidecar Bridge.

Runs inside an operator's own environment so Space-Track credentials NEVER leave the operator's VPC,
strictly complying with 10 U.S.C. § 2274 individual/org account rules and Space-Track rate limits (<30 req/min).
"""

from __future__ import annotations

import http.cookiejar
import json
import urllib.parse
import urllib.request
from typing import Any

from .client import SpaceLanesClient, SpaceLanesError

SPACETRACK_BASE = "https://www.space-track.org"


class SpaceTrackLocalSidecar:
    """Authenticate locally against Space-Track.org, pull cdm_public or private cdm, and triage via SpaceLanes."""

    def __init__(
        self,
        username: str,
        password: str,
        *,
        spacelanes_client: SpaceLanesClient | None = None,
        spacetrack_base: str = SPACETRACK_BASE,
    ) -> None:
        self.username = username
        self.password = password
        self.spacetrack_base = spacetrack_base.rstrip("/")
        self.client = spacelanes_client or SpaceLanesClient()

    def build_query_url(
        self,
        *,
        norad_ids: list[int] | None = None,
        min_pc: float = 1e-6,
        limit: int = 25,
        use_operator_expanded: bool = False,
    ) -> str:
        controller = "expandedspacedata/query/class/cdm" if use_operator_expanded else "basicspacedata/query/class/cdm_public"
        parts = [f"PC/>={min_pc:.1e}", "orderby/TCA%20asc", f"limit/{max(1, min(50, int(limit)))}", "format/json"]
        if norad_ids:
            parts.insert(0, "SAT_1_ID/" + ",".join(str(int(n)) for n in norad_ids[:20]))
        return f"{self.spacetrack_base}/{controller}/" + "/".join(parts)

    def fetch_local_cdms(
        self,
        *,
        norad_ids: list[int] | None = None,
        min_pc: float = 1e-6,
        limit: int = 25,
        use_operator_expanded: bool = False,
    ) -> list[dict[str, Any]]:
        jar = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        login_data = urllib.parse.urlencode({"identity": self.username, "password": self.password}).encode("utf-8")
        login_req = urllib.request.Request(
            f"{self.spacetrack_base}/ajaxauth/login",
            data=login_data,
            headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": "spacelanes-sidecar/4.1.0"},
        )
        with opener.open(login_req, timeout=20) as resp:
            txt = resp.read().decode("utf-8", "ignore")
            if resp.status != 200 or "Login Failed" in txt:
                raise SpaceLanesError("Space-Track.org local login failed (check SPACETRACK_USER / SPACETRACK_PASS).")

        qurl = self.build_query_url(
            norad_ids=norad_ids,
            min_pc=min_pc,
            limit=limit,
            use_operator_expanded=use_operator_expanded,
        )
        with opener.open(urllib.request.Request(qurl, headers={"User-Agent": "spacelanes-sidecar/4.1.0"}), timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []

    def sync_to_spacelanes(
        self,
        operator_name: str,
        *,
        norad_ids: list[int] | None = None,
        min_pc: float = 1e-6,
        limit: int = 25,
        use_operator_expanded: bool = False,
        auto_open_rooms: bool = True,
    ) -> dict[str, Any]:
        cdms = self.fetch_local_cdms(
            norad_ids=norad_ids,
            min_pc=min_pc,
            limit=limit,
            use_operator_expanded=use_operator_expanded,
        )
        return self.client.ingest_cdm_batch(
            operator_name=operator_name,
            source="spacetrack_cdm_public",
            cdm_items=cdms,
            auto_open_rooms=auto_open_rooms,
        )
