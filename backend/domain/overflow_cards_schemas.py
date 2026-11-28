from typing import Annotated

from pydantic import BaseModel, ConfigDict, FiniteFloat, StringConstraints

class ScoreLeak(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reading: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class OpenOverflow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    token: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class ConfirmPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticket: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
