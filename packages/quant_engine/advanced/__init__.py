"""
Pro-advanced analytics (factor model, optimizer).

Deferred for a later API surface; core Phase 1 exit is covered by MTM/risk/Monte Carlo in quant_engine.
"""

from quant_engine.advanced.factors import build_adaptive_risk_model, optimize_portfolio

__all__ = ["build_adaptive_risk_model", "optimize_portfolio"]
