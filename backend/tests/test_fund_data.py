from unittest.mock import patch, MagicMock
import pandas as pd
from app.services.fund_data import AkshareFundProvider

def test_gold_etf_classified_as_gold():
    p = AkshareFundProvider()
    with patch.object(p, "_name", return_value="华安黄金ETF"):
        meta = p.fetch("518880")
        assert meta.asset_type == "gold"
        assert meta.sector_breakdown == {"黄金": 1.0}

def test_fund_meta_aggregates_sectors():
    p = AkshareFundProvider()
    df = pd.DataFrame({
        "股票代码": ["600519", "000858", "601318"],
        "占净值比例": [10.0, 8.0, 6.0],
        "行业": ["白酒", "白酒", "保险"],
    })
    with patch.object(p, "_name", return_value="某混合基金"), \
         patch("app.services.fund_data.ak.fund_portfolio_hold_em", return_value=df):
        meta = p.fetch("000123")
        assert meta.asset_type == "fund"
        assert meta.top_holdings == ["600519", "000858", "601318"]
        assert abs(meta.sector_breakdown["白酒"] - 0.18) < 1e-6
        assert abs(meta.sector_breakdown["保险"] - 0.06) < 1e-6

def test_etf_code_classified_as_etf():
    p = AkshareFundProvider()
    with patch.object(p, "_name", return_value="沪深300ETF"), \
         patch.object(p, "_holdings", return_value=({}, [])):
        assert p.fetch("510300").asset_type == "etf"
