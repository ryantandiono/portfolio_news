"""Shared API request models."""

from pydantic import BaseModel, Field


class ScenarioOptions(BaseModel):
    scenario_ids: list[str] = Field(default_factory=list)
    shock_overrides: dict[str, float] = Field(default_factory=dict)
