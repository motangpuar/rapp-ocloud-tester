import pytest

from rapp_tester import app as rapp


@pytest.fixture
def client():
    return rapp.app.test_client()


def test_generate_permutations_merges_nfs():
    nfs = [
        {"parameters": {"wr_isolcpus": [8, 14]}},
        {"parameters": {"iperf_bandwidth_mbps": [100, 400, 700]}},
        {},
    ]
    perms = rapp.generate_permutations(nfs)
    assert len(perms) == 6
    assert {"wr_isolcpus": 8, "iperf_bandwidth_mbps": 100} in perms


def test_generate_permutations_without_parameters():
    assert rapp.generate_permutations([{}]) == [{}]


def test_build_helm_values_applies_parameters():
    nf = {
        "parameters": {"wr_isolcpus": [8, 14]},
        "baseline": {"wr_isolcpus": 10, "memory": "16Gi"},
        "extra": {"amfhost": "192.168.8.103"},
    }
    image = {"repository": "oai", "version": "w04"}
    values = rapp.build_helm_values(nf, {"wr_isolcpus": 14}, image)
    assert values["resources"]["limits"]["nf"] == {"wr_isolcpus": 14, "memory": "16Gi"}
    assert values["config"] == {"amfhost": "192.168.8.103", "wr_isolcpus": 14}
    assert values["nfimage"] == {"repository": "oai", "version": "w04"}
    assert nf["baseline"]["wr_isolcpus"] == 10


def test_compute_averages():
    runs = [
        {
            "iperf": {"throughput_mbps": 100, "jitter_ms": 1, "lost_percent": 0},
            "ue_status": {"signal": {"rsrp": -80, "rsrq": -10, "sinr": 20}},
        },
        {
            "iperf": {"throughput_mbps": 200, "jitter_ms": 3, "lost_percent": 2},
            "ue_status": {"signal": {"rsrp": -90, "rsrq": -12, "sinr": 10}},
        },
    ]
    avg = rapp.compute_averages(runs)
    assert avg["avg_throughput_mbps"] == 150
    assert avg["avg_rsrp_dbm"] == -85
    assert avg["successful_runs"] == 2


def test_health(client):
    assert client.get("/health").get_json() == {"status": "healthy"}


def test_versioned_and_plain_routes_match(client):
    assert client.get("/tests/list").get_json() == client.get("/tests/1.0.0/list").get_json()


def test_run_requires_token(client):
    assert client.post("/tests/run/anything").status_code == 401


def test_sideload_check_reports_unreachable(client, monkeypatch):
    monkeypatch.setattr(
        rapp.db,
        "get_all_sideloads",
        lambda: [{"instance_id": "x", "node_name": "n", "ip_address": "127.0.0.1", "port": 1}],
    )
    body = client.get("/sideload/check").get_json()
    assert body[0]["http_status"] is None
    assert body[0]["health"]["status"] == "FAIL"
