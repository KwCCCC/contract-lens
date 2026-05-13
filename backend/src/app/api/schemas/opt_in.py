from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class OptInBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opt_in: bool
