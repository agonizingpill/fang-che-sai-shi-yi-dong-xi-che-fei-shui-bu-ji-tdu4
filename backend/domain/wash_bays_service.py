from sqlalchemy import select

from core.queueing import submit, result
from core.records import get, insert, need, scan, update
from domain.wash_bays_model import wash_bays
from domain.water_checks_model import water_checks
from domain.overflow_cards_model import overflow_cards
from domain.water_handoffs_model import water_handoffs


def inspect_liner(conn, user, data):
    row=get(conn,wash_bays,data.bay,lock=True)
    need(data.proof==row['tarp'],'膜边凭据不属于此工位')
    return update(conn,wash_bays,data.bay,rubber_intact=True)
