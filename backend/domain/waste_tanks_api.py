from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from core.records import scan
from core.roles import READ, WRITE
from domain import waste_tanks_service as service
from domain.waste_tanks_model import tank_reservations
from domain.waste_tanks_schemas import AcceptOrder, RegisterTank, StartWash, WeighReservation

router = APIRouter()


@router.get('/waste_tanks')
def list_waste_tanks(user=Depends(actor)):
    allow(user, READ)
    with transaction() as conn:
        return service.tank_summary(conn)


@router.post('/waste_tanks/register')
def register_tank(data: RegisterTank, user=Depends(actor)):
    allow(user, WRITE)
    with transaction() as conn:
        output = service.register_tank(conn, user, data)
        record(conn, user, 'waste_tanks.register')
        return output


@router.get('/tank_reservations')
def list_reservations(user=Depends(actor)):
    allow(user, READ)
    with transaction() as conn:
        return scan(conn, tank_reservations)


@router.get('/tank_reservations/open')
def list_open_reservations(user=Depends(actor)):
    allow(user, READ)
    with transaction() as conn:
        return service.open_reservations(conn)


@router.post('/tank_reservations/accept-order')
def accept_order(data: AcceptOrder, user=Depends(actor)):
    allow(user, WRITE)
    with transaction() as conn:
        output = service.accept_order(conn, user, data)
        record(conn, user, 'tank_reservations.accept_order')
        return output


@router.post('/tank_reservations/start-wash')
def start_wash(data: StartWash, user=Depends(actor)):
    allow(user, WRITE)
    with transaction() as conn:
        output = service.start_wash(conn, user, data)
        record(conn, user, 'tank_reservations.start_wash')
        return output


@router.post('/tank_reservations/weigh')
def weigh_reservation(data: WeighReservation, user=Depends(actor)):
    allow(user, WRITE)
    with transaction() as conn:
        output = service.weigh_reservation(conn, user, data)
        record(conn, user, 'tank_reservations.weigh')
        return output
