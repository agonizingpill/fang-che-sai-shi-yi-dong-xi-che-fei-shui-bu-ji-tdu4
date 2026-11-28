from sqlalchemy import select

from core.queueing import submit, result
from core.records import get, insert, need, scan, update
from domain.wash_bays_model import wash_bays
from domain.water_checks_model import water_checks
from domain.overflow_cards_model import overflow_cards
from domain.water_handoffs_model import water_handoffs


def weigh_bucket(conn, user, data):
    bay=get(conn,wash_bays,data.bay,lock=True)
    need(bay['rubber_intact'],'工位膜边未通过')
    need(0<data.expected_l<=bay['rated_l'] and 0<=data.actual_l<=data.expected_l and
         0<=data.cloud_ntu<=300,'桶样读数超出工位量程')
    return insert(conn,water_checks,**data.model_dump(),baseline=False)
