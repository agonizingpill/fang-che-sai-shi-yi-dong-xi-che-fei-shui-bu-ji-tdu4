from typing import Annotated

from pydantic import BaseModel, ConfigDict, FiniteFloat, StringConstraints

class InspectLiner(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bay: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    proof: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
