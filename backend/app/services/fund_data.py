from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol
import akshare as ak  # heavy import, kept at module level for caching


@dataclass
class FundMeta:
    code: str
    name: str
    asset_type: str           # "fund" / "etf" / "gold"
    sector_breakdown: dict    # {"半导体": 0.32, ...}
    top_holdings: list[str]   # ["600519", ...]


class FundDataProvider(Protocol):
    def fetch(self, code: str) -> FundMeta: ...


class AkshareFundProvider:
    """Production provider. Pulls latest reported holdings via akshare."""

    GOLD_ETFS = {"518880", "159934", "159937"}

    def fetch(self, code: str) -> FundMeta:
        if code in self.GOLD_ETFS:
            return FundMeta(code=code, name=self._name(code), asset_type="gold",
                            sector_breakdown={"黄金": 1.0}, top_holdings=[])

        name = self._name(code)
        sectors, top = self._holdings(code)
        asset_type = "etf" if code.startswith(("5", "1")) else "fund"
        return FundMeta(code=code, name=name, asset_type=asset_type,
                        sector_breakdown=sectors, top_holdings=top)

    def _name(self, code: str) -> str:
        try:
            df = ak.fund_individual_basic_info_xq(symbol=code)
            return str(df.loc[df["item"] == "基金名称", "value"].iloc[0])
        except Exception:
            return code

    def _holdings(self, code: str) -> tuple[dict, list[str]]:
        try:
            df = ak.fund_portfolio_hold_em(symbol=code, date=None)
            top10 = df.head(10)
            holdings = [str(c) for c in top10["股票代码"].tolist()]
            # sector breakdown: aggregate by 行业 if present, else empty
            sectors: dict = {}
            if "行业" in df.columns:
                grouped = df.groupby("行业")["占净值比例"].sum()
                sectors = {str(k): float(v) / 100 for k, v in grouped.items()}
            return sectors, holdings
        except Exception:
            return {}, []
