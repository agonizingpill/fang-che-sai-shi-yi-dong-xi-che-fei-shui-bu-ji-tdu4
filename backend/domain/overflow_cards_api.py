from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from core.records import scan
from domain import overflow_cards_service as service
from domain.overflow_cards_model import overflow_cards
from domain.overflow_cards_schemas import ScoreLeak, OpenOverflow, ConfirmPatch

router = APIRouter()

@router.get('/overflow_cards')
def list_overflow_cards(user=Depends(actor)):
    with transaction() as conn:
        return scan(conn, overflow_cards)


@router.post('/overflow_cards/score-leak')
def score_leak(data: ScoreLeak, user=Depends(actor)):
    allow(user, ('operator', 'reviewer'))
    with transaction() as conn:
        output = service.score_leak(conn, user, data)
        record(conn, user, 'overflow_cards.score_leak')
        return output


@router.post('/overflow_cards/open-overflow')
def open_overflow(data: OpenOverflow, user=Depends(actor)):
    allow(user, ('operator', 'reviewer'))
    with transaction() as conn:
        output = service.open_overflow(conn, user, data)
        record(conn, user, 'overflow_cards.open_overflow')
        return output


@router.post('/overflow_cards/confirm-patch')
def confirm_patch(data: ConfirmPatch, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.confirm_patch(conn, user, data)
        record(conn, user, 'overflow_cards.confirm_patch')
        return output
