from typing import Annotated

from pydantic import BaseModel, ConfigDict, FiniteFloat, StringConstraints

Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Liters = FiniteFloat


class RegisterTank(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    capacity_l: Liters


class AcceptOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    tank: Code
    bay: Code
    planned_l: Liters


class StartWash(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code


class WeighReservation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    actual_l: Liters
