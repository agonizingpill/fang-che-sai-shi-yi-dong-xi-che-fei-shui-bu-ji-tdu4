from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from core.records import scan
from domain import wash_bays_service as service
from domain.wash_bays_model import wash_bays
from domain.wash_bays_schemas import InspectLiner

router = APIRouter()

@router.get('/wash_bays')
def list_wash_bays(user=Depends(actor)):
    with transaction() as conn:
        return scan(conn, wash_bays)


@router.post('/wash_bays/inspect-liner')
def inspect_liner(data: InspectLiner, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.inspect_liner(conn, user, data)
        record(conn, user, 'wash_bays.inspect_liner')
        return output
