from typing import Annotated

from pydantic import BaseModel, ConfigDict, FiniteFloat, StringConstraints

class WeighBucket(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    bay: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    expected_l: FiniteFloat
    actual_l: FiniteFloat
    cloud_ntu: FiniteFloat
