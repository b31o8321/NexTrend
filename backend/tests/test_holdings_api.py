from fastapi.testclient import TestClient
from app.main import app
from app.routers.holdings import set_provider
from app.services.fund_data import FundMeta

class StubProvider:
    def fetch(self, code: str) -> FundMeta:
        return FundMeta(code=code, name=f"Stub {code}", asset_type="etf",
                        sector_breakdown={"测试": 1.0}, top_holdings=["600519"])

def setup_module():
    set_provider(StubProvider())


def test_create_and_list_holding(db_session):
    client = TestClient(app)
    r = client.post("/api/holdings", json={"code": "510300", "shares": 1000})
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == "510300"
    assert body["asset_type"] == "etf"
    assert body["sector_breakdown"] == {"测试": 1.0}

    r2 = client.get("/api/holdings")
    assert r2.status_code == 200
    assert any(h["code"] == "510300" for h in r2.json())


def test_duplicate_code_rejected(db_session):
    client = TestClient(app)
    client.post("/api/holdings", json={"code": "518880", "shares": 100})
    r = client.post("/api/holdings", json={"code": "518880", "shares": 200})
    assert r.status_code == 409
