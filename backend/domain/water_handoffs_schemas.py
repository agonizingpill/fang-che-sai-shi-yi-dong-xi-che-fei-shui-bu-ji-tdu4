from typing import Annotated

from pydantic import BaseModel, ConfigDict, FiniteFloat, StringConstraints

class HandoffWater(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    ticket: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    full_bucket: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    empty_code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    receiver: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
