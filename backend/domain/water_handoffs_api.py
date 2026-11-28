from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from core.records import scan
from domain import water_handoffs_service as service
from domain.water_handoffs_model import water_handoffs
from domain.water_handoffs_schemas import HandoffWater

router = APIRouter()

@router.get('/water_handoffs')
def list_water_handoffs(user=Depends(actor)):
    with transaction() as conn:
        return scan(conn, water_handoffs)


@router.post('/water_handoffs/handoff-water')
def handoff_water(data: HandoffWater, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.handoff_water(conn, user, data)
        record(conn, user, 'water_handoffs.handoff_water')
        return output
