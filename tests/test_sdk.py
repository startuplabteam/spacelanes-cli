import io
import json
from spacelanes import SpaceLanesClient, SpaceTrackLocalSidecar, __version__
from spacelanes.mcp_stdio import run_stdio_bridge


def test_sdk_version_and_spacetrack_query_builder():
    assert __version__ == "5.5.0"
    sc = SpaceTrackLocalSidecar("ops@example.com", "secret")
    url_pub = sc.build_query_url(norad_ids=[49143, 39084], min_pc=1e-5, limit=10)
    assert "/basicspacedata/query/class/cdm_public/SAT_1_ID/49143,39084/" in url_pub
    url_exp = sc.build_query_url(norad_ids=[25544], use_operator_expanded=True)
    assert "/expandedspacedata/query/class/cdm/SAT_1_ID/25544/" in url_exp


def test_underwriter_sample_audits_endpoint_path():
    calls = []

    class CaptureClient(SpaceLanesClient):
        def _request(self, method, path, body=None):
            calls.append((method, path))
            return {"schema": "spacelanes.broker_sample_audits.v1", "count": 3}

    c = CaptureClient()
    c.underwriter_sample_audits()
    c.underwriter_sample_audits("iceye-sar")
    assert calls == [
        ("GET", "/api/v1/underwriting/sample-audits"),
        ("GET", "/api/v1/underwriting/sample-audits/iceye-sar"),
    ]


def test_stdio_mcp_bridge_forwarding():
    class DummyClient(SpaceLanesClient):
        def mcp_rpc(self, method, params=None, req_id=1):
            return {"jsonrpc": "2.0", "id": req_id, "result": {"echo": method, "tools_count": 28}}

    inp = io.StringIO(json.dumps({"jsonrpc": "2.0", "id": 7, "method": "tools/list", "params": {}}) + "\n")
    out = io.StringIO()
    rc = run_stdio_bridge(DummyClient(), stdin=inp, stdout=out)
    assert rc == 0
    parsed = json.loads(out.getvalue().strip())
    assert parsed["id"] == 7
    assert parsed["result"]["tools_count"] == 28


def test_v54_moat_client_methods():
    from spacelanes.client import SpaceLanesClient
    c = SpaceLanesClient("https://example.test")
    seen = []
    c._request = lambda m, path, body=None: seen.append((m, path, body)) or {"ok": True}
    c.pipeline_health()
    c.watchouts(operator="PLANET", limit=5)
    c.foster_pc(miss_x_m=150, miss_y_m=80)
    c.escrow_network_stats()
    c.custom_underwriting_certificate(operator_query="CAPELLA", insured_value_per_sat_usd_m=25.0)
    assert seen[0][:2] == ("GET", "/api/v1/pipelines/health")
    assert seen[1][0] == "GET" and "/api/v1/watchouts?" in seen[1][1]
    assert seen[2][0] == "GET" and "/api/v1/physics/foster-pc?" in seen[2][1]
    assert seen[3][:2] == ("GET", "/api/v1/escrow/network-stats?limit=12")
    assert seen[4][:2] == ("POST", "/api/v1/underwriting/custom-certificate")
