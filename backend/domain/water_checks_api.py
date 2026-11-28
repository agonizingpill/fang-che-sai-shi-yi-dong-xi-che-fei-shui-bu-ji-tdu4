from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from core.records import scan
from domain import water_checks_service as service
from domain.water_checks_model import water_checks
from domain.water_checks_schemas import WeighBucket

router = APIRouter()

@router.get('/water_checks')
def list_water_checks(user=Depends(actor)):
    with transaction() as conn:
        return scan(conn, water_checks)


@router.post('/water_checks/weigh-bucket')
def weigh_bucket(data: WeighBucket, user=Depends(actor)):
    allow(user, ('operator', 'reviewer'))
    with transaction() as conn:
        output = service.weigh_bucket(conn, user, data)
        record(conn, user, 'water_checks.weigh_bucket')
        return output
