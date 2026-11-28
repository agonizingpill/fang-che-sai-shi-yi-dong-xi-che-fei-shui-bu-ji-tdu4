from sqlalchemy import select

from core.queueing import submit, result
from core.records import get, insert, need, scan, update
from domain.wash_bays_model import wash_bays
from domain.water_checks_model import water_checks
from domain.overflow_cards_model import overflow_cards
from domain.water_handoffs_model import water_handoffs


def score_leak(conn, user, data):
    row=get(conn,water_checks,data.reading)
    refs=[x for x in scan(conn,water_checks) if x['bay']==row['bay'] and x['baseline'] and x['code']!=row['code']]
    need(len(refs)>=24,'同一工位的签认基线不足')
    return submit(user,{'candidate':row,'reference':refs})


def open_overflow(conn, user, data):
    run=result(user,data.token); m=run['result']
    need(m['distance']>m['cutoff'],'稳健距离无异常证据')
    return insert(conn,overflow_cards,code=data.code,reading=run['input']['candidate']['code'],
                distance=m['distance'],cutoff=m['cutoff'],state='待补膜复查',token=data.token)


def confirm_patch(conn, user, data):
    row=get(conn,overflow_cards,data.ticket,lock=True)
    need(row['state']=='待补膜复查' and data.reason.startswith('PATCH-'),'缺有效补膜凭证或已处置')
    return update(conn,overflow_cards,data.ticket,state='可移交 '+data.reason)
