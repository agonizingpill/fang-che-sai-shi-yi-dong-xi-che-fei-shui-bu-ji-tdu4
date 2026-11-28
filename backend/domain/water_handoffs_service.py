from sqlalchemy import select

from core.queueing import submit, result
from core.records import get, insert, need, scan, update
from domain.wash_bays_model import wash_bays
from domain.water_checks_model import water_checks
from domain.overflow_cards_model import overflow_cards
from domain.water_handoffs_model import water_handoffs


def handoff_water(conn, user, data):
    row=get(conn,overflow_cards,data.ticket,lock=True)
    need(row['state'].startswith('可移交'),'当前未完成补膜复查')
    need(data.full_bucket.startswith('DR-') and data.empty_code.startswith('EMP-') and
         len(data.empty_code)>=6,'缺少对侧空桶确认码')
    need(not any(x['full_bucket']==data.full_bucket or x['empty_code']==data.empty_code
                 for x in scan(conn,water_handoffs)),'交接桶码已经在此前回执使用')
    transfer=insert(conn,water_handoffs,**data.model_dump())
    update(conn,overflow_cards,data.ticket,state='已核销')
    return transfer
