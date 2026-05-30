"""Advanced analytics ported from portfolio_saas (Pro tier)."""

from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd
import yfinance as yf
from scipy.optimize import minimize
from sklearn.linear_model import LinearRegression


def build_adaptive_risk_model(tickers: List[str], portfolio_returns: pd.Series, rfr: float) -> dict:
    if portfolio_returns.empty or len(portfolio_returns) < 30:
        return {"Alpha_Ann": 0.0, "Exposures": {}, "R_Squared": 0.0}

    factor_mapping = {"SPY": "Market_Beta", "VUG": "Growth_Factor", "VTV": "Value_Factor"}
    if any("." in t and not t.endswith(".US") for t in tickers):
        factor_mapping["EEM"] = "Emerging_Markets"
        factor_mapping["UUP"] = "USD_Strength"
    if any(t in ["TLT", "AGG", "BND", "IEF"] for t in tickers):
        factor_mapping["IEF"] = "Interest_Rate_Risk"

    f_data = yf.download(list(factor_mapping.keys()), period="10y", progress=False)["Close"]
    if f_data.empty:
        return {"Alpha_Ann": 0.0, "Exposures": {}, "R_Squared": 0.0}

    if f_data.index.tz is not None:
        f_data.index = f_data.index.tz_localize(None)
    f_returns = f_data.pct_change().dropna().rename(columns=factor_mapping)
    combined = pd.concat([portfolio_returns.rename("Port"), f_returns], axis=1).dropna()
    if combined.empty:
        return {"Alpha_Ann": 0.0, "Exposures": {}, "R_Squared": 0.0}

    y = combined["Port"] - ((1 + rfr) ** (1 / 252) - 1)
    X = combined[list(factor_mapping.values())]
    model = LinearRegression().fit(X, y)
    return {
        "Alpha_Ann": float(model.intercept_ * 252),
        "Exposures": {name: float(coef) for name, coef in zip(X.columns, model.coef_)},
        "R_Squared": float(model.score(X, y)),
    }


def optimize_portfolio(returns_df: pd.DataFrame, rfr: float) -> Dict[str, float]:
    if returns_df.empty:
        return {}
    num_assets = len(returns_df.columns)
    if num_assets == 1:
        return {returns_df.columns[0]: 1.0}

    mu = returns_df.mean() * 252
    cov = returns_df.cov() * 252

    def neg_sharpe(w, mu, cov, rfr):
        p_ret = np.sum(mu * w)
        p_vol = np.sqrt(np.dot(w.T, np.dot(cov, w)))
        return -(p_ret - rfr) / p_vol if p_vol > 0 else 0

    cons = ({"type": "eq", "fun": lambda x: np.sum(x) - 1},)
    bounds = tuple((0, 1) for _ in range(num_assets))
    init = [1.0 / num_assets] * num_assets
    res = minimize(neg_sharpe, init, args=(mu, cov, rfr), method="SLSQP", bounds=bounds, constraints=cons)
    cleaned = [round(w, 4) if w > 0.0001 else 0.0 for w in res.x]
    return {col: weight for col, weight in zip(returns_df.columns, cleaned)}
