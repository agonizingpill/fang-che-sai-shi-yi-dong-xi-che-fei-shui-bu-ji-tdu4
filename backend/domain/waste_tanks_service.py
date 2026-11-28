from sqlalchemy import case, func, select

from core.records import get, insert, need, scan, update
from domain.tank_forecast import ForecastError, fit_upper_bound
from domain.wash_bays_model import wash_bays
from domain.waste_tanks_model import tank_reservations, waste_tanks
from domain.water_checks_model import water_checks

OPEN_STATES = ('已预留', '已开洗')
EPS = 1e-9


def _baseline_samples(conn, bay):
    rows = conn.execute(
        select(water_checks.c.expected_l, water_checks.c.actual_l)
        .where(water_checks.c.bay == bay, water_checks.c.baseline.is_(True))
    ).all()
    return [{'expected_l': r.expected_l, 'actual_l': r.actual_l} for r in rows]


def _tank_usage(conn, tank):
    """同一事务内汇总：已结算按实收、未结按预留，返回 (已用, 未结预留)。"""
    used_closed, reserved_open = conn.execute(
        select(
            func.coalesce(func.sum(case((tank_reservations.c.state == '已称重',
                                         tank_reservations.c.actual_l), else_=0.0)), 0.0),
            func.coalesce(func.sum(case((tank_reservations.c.state.in_(OPEN_STATES),
                                         tank_reservations.c.reserved_l), else_=0.0)), 0.0),
        ).where(tank_reservations.c.tank == tank)
    ).one()
    return float(used_closed), float(reserved_open)


def register_tank(conn, user, data):
    need(data.capacity_l > 0, '废水箱容量须为正数')
    existing = conn.execute(select(waste_tanks.c.code).where(waste_tanks.c.code == data.code)).first()
    need(existing is None, '废水箱编号已存在')
    return insert(conn, waste_tanks, **data.model_dump())


def accept_order(conn, user, data):
    need(data.planned_l > 0, '计划用水量须为正数')
    get(conn, wash_bays, data.bay)
    # 锁定废水箱行：两单同时提交在此串行化，杜绝超占
    tank = get(conn, waste_tanks, data.tank, lock=True)
    duplicate = conn.execute(
        select(tank_reservations.c.code).where(tank_reservations.c.code == data.code)
    ).first()
    need(duplicate is None, '预留单号已存在，请勿重复接单')

    samples = _baseline_samples(conn, data.bay)
    try:
        forecast = fit_upper_bound(samples, data.planned_l)
    except ForecastError as exc:
        # 估不出来：暂缓开洗，不产生任何预留
        need(False, str(exc))

    # 回收量不可能超过计划用水量，统计上界超出时以计划量为限
    reserved_l = min(forecast['upper_bound_l'], data.planned_l)
    forecast['planned_l'] = data.planned_l
    forecast['reserved_l'] = round(reserved_l, 4)

    used_closed, reserved_open = _tank_usage(conn, data.tank)
    remaining = tank['capacity_l'] - used_closed - reserved_open
    need(reserved_l <= remaining + EPS,
         f'废水箱余量不足（剩余 {round(remaining, 2)} L，需预留 {round(reserved_l, 2)} L），暂缓接单')

    return insert(conn, tank_reservations, code=data.code, tank=data.tank, bay=data.bay,
                  planned_l=data.planned_l, reserved_l=round(reserved_l, 4), actual_l=None,
                  state='已预留', forecast=forecast)


def start_wash(conn, user, data):
    row = get(conn, tank_reservations, data.code, lock=True)
    # 断线重试：已开洗或已称重直接回原单，不再次扣减箱容
    if row['state'] in ('已开洗', '已称重'):
        return row
    need(row['state'] == '已预留', '当前状态不能开洗')
    return update(conn, tank_reservations, data.code, state='已开洗')


def weigh_reservation(conn, user, data):
    need(data.actual_l >= 0, '实收回收量不能为负')
    row = get(conn, tank_reservations, data.code, lock=True)
    if row['state'] == '已称重':
        # 断线重试：实收一致即幂等返回，不一致则拒绝篡改已结算数据
        need(abs(float(row['actual_l']) - data.actual_l) <= EPS, '该单已称重结算，实收不可更改')
        return row
    need(row['state'] in OPEN_STATES, '当前状态不能称重')
    # 用实收替掉预留；实收超出预留也照实入账（余量约束在接单时控制）
    return update(conn, tank_reservations, data.code,
                  actual_l=data.actual_l, state='已称重')


def tank_summary(conn):
    result = []
    for tank in scan(conn, waste_tanks):
        used_closed, reserved_open = _tank_usage(conn, tank['code'])
        result.append({
            'code': tank['code'],
            'capacity_l': tank['capacity_l'],
            'used_closed_l': round(used_closed, 4),
            'reserved_open_l': round(reserved_open, 4),
            'remaining_l': round(tank['capacity_l'] - used_closed - reserved_open, 4),
        })
    return result


def open_reservations(conn):
    rows = conn.execute(
        select(tank_reservations).where(tank_reservations.c.state.in_(OPEN_STATES))
        .order_by(tank_reservations.c.code)
    ).mappings().all()
    return [dict(row) for row in rows]
