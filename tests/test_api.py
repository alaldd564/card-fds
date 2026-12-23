import pytest
from fastapi.testclient import TestClient

from fds.api import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def body(client, **changes):
    card = client.get("/meta").json()["cards"][0]
    base = {
        "card_id": card,
        "ts": "2025-12-30T23:40:00",
        "amount": 980.5,
        "category": "shopping_net",
    }
    return {**base, **changes}


def test_suspicious_transaction_gets_alert_and_reasons(client):
    result = client.post("/score", json=body(client)).json()
    assert result["alert"] is True
    assert result["score"] >= result["threshold"]
    assert 1 <= len(result["reasons"]) <= 3


def test_ordinary_transaction_passes(client):
    data = body(client, ts="2025-12-30T14:00:00", amount=45, category="food_dining")
    assert client.post("/score", json=data).json()["alert"] is False


def test_new_transaction_gets_the_same_score_as_the_stored_one(client):
    """화면 목록과 /score가 같은 피처 계산을 쓰는지 확인한다."""
    scorer = app.state.scorer
    raw = scorer.history.set_index("tx_id")
    for item in client.get("/transactions", params={"sort": "score", "limit": 5}).json()["items"]:
        tx = raw.loc[item["tx_id"]]
        data = {k: item[k] for k in ("card_id", "ts", "amount", "category")}
        data |= {"merch_lat": tx["merch_lat"], "merch_long": tx["merch_long"]}
        result = client.post("/score", json=data).json()
        assert result["score"] == pytest.approx(item["score"], abs=1e-9)


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": 0},
        {"amount": -5},
        {"category": "casino"},
        {"ts": "2024-01-01T00:00:00"},
        {"ts": "2025-12-30T23:40:00+09:00"},
        {"ts": "어제"},
        {"merch_lat": 91},
    ],
)
def test_bad_input_is_rejected(client, changes):
    assert client.post("/score", json=body(client, **changes)).status_code == 422


def test_unknown_card_and_transaction_return_404(client):
    assert client.post("/score", json=body(client, card_id="X")).status_code == 404
    assert client.get("/transactions/없는거래").status_code == 404


def test_queue_filters_and_paging(client):
    meta = client.get("/meta").json()
    alerts = client.get("/transactions", params={"alert": True, "limit": 200}).json()
    assert alerts["total"] == meta["alerts"]
    assert all(item["alert"] for item in alerts["items"])
    first = client.get("/transactions", params={"limit": 2}).json()["items"]
    second = client.get("/transactions", params={"limit": 1, "offset": 1}).json()["items"]
    assert first[1] == second[0]


def test_same_day_spending_does_not_hide_an_obvious_fraud(client):
    """사기 직전에 정상 거래가 있어도 대부분의 카드에서 경보가 울려야 한다."""
    cards = client.get("/meta").json()["cards"]
    results = [client.post("/score", json=body(client, card_id=card)).json() for card in cards]
    assert sum(r["alert"] for r in results) / len(cards) >= 0.9


def test_detail_shows_only_earlier_history_and_no_label(client):
    tx_id = client.get("/transactions", params={"alert": True}).json()["items"][0]["tx_id"]
    detail = client.get(f"/transactions/{tx_id}").json()
    assert detail["reasons"]
    assert detail["history"] and all(h["ts"] < detail["ts"] for h in detail["history"])
    assert "is_fraud" not in detail


def test_history_marks_earlier_alerts_the_same_way_as_the_queue(client):
    alerts = client.get("/transactions", params={"alert": True, "limit": 200}).json()["items"]
    ids = {item["tx_id"] for item in alerts}
    seen = set()
    for item in alerts:
        for past in client.get(f"/transactions/{item['tx_id']}").json()["history"]:
            expected = past["tx_id"] in ids if past["ts"] >= "2025-12-18" else None
            assert past["alert"] is expected
            seen.add(past["alert"])
    assert seen == {True, False, None}


def test_meta_reports_validation_results(client):
    result = client.get("/meta").json()["validation"]
    assert (result["start"], result["end"]) == ("2025-07-01", "2025-09-30")
    assert 0 < result["caught"] <= min(result["frauds"], result["alerts"])
