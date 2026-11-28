import threading
from contextlib import contextmanager

import pytest
from fastapi import HTTPException
from sqlalchemy import text

from core.db import transaction
from core.db import transaction as db_transaction
from core.records import scan
from domain import waste_tanks_service as service
from domain.waste_tanks_model import tank_reservations
from domain.waste_tanks_schemas import AcceptOrder, RegisterTank, StartWash, WeighReservation

USER = {'sub': 'operator@demo.test', 'role': 'operator'}


@contextmanager
def serialized_transaction(critical_section_lock):
    """模拟 MySQL SELECT ... FOR UPDATE：临界区锁持有到事务提交/回滚后才释放。"""
    critical_section_lock.acquire()
    try:
        with db_transaction() as conn:
            yield conn
    finally:
        critical_section_lock.release()


def accept(code, tank='TANK-1', bay='BAY-P', planned=44.0):
    return AcceptOrder(code=code, tank=tank, bay=bay, planned_l=planned)


def test_forecast_upper_bound_above_point_estimate(conn_factory):
    with transaction() as conn:
        out = service.accept_order(conn, USER, accept('RSV-1'))
    assert out['state'] == '已预留'
    fc = out['forecast']
    # 95% 单侧预测上界须高于点估计，且不超过计划用水量
    assert fc['upper_bound_l'] > fc['point_estimate_l']
    assert out['reserved_l'] == min(fc['upper_bound_l'], 44.0)
    assert out['reserved_l'] <= 44.0


def test_hold_when_baseline_insufficient(conn_factory):
    # BAY-R 没有任何已签桶样 -> 估不出来，暂缓开洗，不留预留
    with pytest.raises(HTTPException) as exc, transaction() as conn:
        service.accept_order(conn, USER, accept('RSV-X', bay='BAY-R'))
    assert exc.value.status_code == 409 and '暂缓开洗' in exc.value.detail
    with transaction() as conn:
        assert service.open_reservations(conn) == []


def test_hold_when_capacity_short(conn_factory):
    # 把箱容压到只能容纳一单（预留上界约 41.88 L）
    with transaction() as conn:
        conn.execute(text("UPDATE waste_tanks SET capacity_l = 50 WHERE code='TANK-1'"))
    with transaction() as conn:
        first = service.accept_order(conn, USER, accept('RSV-1'))
        r1 = first['reserved_l']
    # 第二单上界约 41.88 L，余量仅剩约 8 L，不足 -> 暂缓（独立事务，回滚不影响第一单）
    with pytest.raises(HTTPException) as exc, transaction() as conn:
        service.accept_order(conn, USER, accept('RSV-2'))
    assert exc.value.status_code == 409 and '余量不足' in exc.value.detail
    with transaction() as conn:
        summary = service.tank_summary(conn)
    assert summary[0]['remaining_l'] == round(50.0 - r1, 4)


def test_two_orders_cannot_oversubscribe_sequential(conn_factory):
    # 紧箱容下的不超占业务不变量（生产 MySQL 由 waste_tanks 行锁串行化保证）
    with transaction() as conn:
        conn.execute(text("UPDATE waste_tanks SET capacity_l = 45 WHERE code='TANK-1'"))
    with transaction() as conn:
        first = service.accept_order(conn, USER, accept('RSV-1'))
        assert first['reserved_l'] <= 45.0
    with pytest.raises(HTTPException) as exc, transaction() as conn:
        service.accept_order(conn, USER, accept('RSV-2'))
    assert exc.value.status_code == 409
    with transaction() as conn:
        assert len(service.open_reservations(conn)) == 1
        assert service.tank_summary(conn)[0]['remaining_l'] >= 0.0


def test_concurrent_accept_serializes_without_overbook(conn_factory):
    # 紧箱容两单并发。SQLite 不支持 SELECT ... FOR UPDATE（生产 MySQL 才有真实行锁），
    # 这里用一把持有到事务结束的锁模拟 FOR UPDATE 串行化，验证锁保护下的不超占逻辑。
    with db_transaction() as conn:
        conn.execute(text("UPDATE waste_tanks SET capacity_l = 45 WHERE code='TANK-1'"))

    section_lock = threading.Lock()
    barrier = threading.Barrier(2)
    outcomes = []

    def worker(code):
        barrier.wait()  # 让两线程尽量同时争抢临界区
        try:
            with serialized_transaction(section_lock) as c:
                service.accept_order(c, USER, accept(code))
            outcomes.append((code, 'ok'))
        except HTTPException as exc:
            outcomes.append((code, f'blocked:{exc.status_code}'))
        except Exception as exc:
            outcomes.append((code, f'error:{type(exc).__name__}'))

    t1 = threading.Thread(target=worker, args=('RSV-A',))
    t2 = threading.Thread(target=worker, args=('RSV-B',))
    t1.start(); t2.start(); t1.join(); t2.join()

    ok = [c for c, r in outcomes if r == 'ok']
    # 临界区串行化后，恰好一单成功、一单因余量不足被拒，无异常
    assert len(ok) == 1
    assert sorted(r for _, r in outcomes) == sorted(['ok', 'blocked:409'])
    with db_transaction() as conn:
        opens = service.open_reservations(conn)
        assert len(opens) == 1 and opens[0]['code'] == ok[0]
        assert service.tank_summary(conn)[0]['remaining_l'] >= 0.0


def test_concurrent_accept_both_ok_when_capacity_allows(conn_factory):
    # 箱容充足时，同样的串行化让两单都成功且都计入未结预留
    section_lock = threading.Lock()
    barrier = threading.Barrier(2)
    outcomes = []

    def worker(code):
        barrier.wait()
        try:
            with serialized_transaction(section_lock) as c:
                service.accept_order(c, USER, accept(code))
            outcomes.append((code, 'ok'))
        except HTTPException as exc:
            outcomes.append((code, f'blocked:{exc.status_code}'))

    t1 = threading.Thread(target=worker, args=('RSV-A',))
    t2 = threading.Thread(target=worker, args=('RSV-B',))
    t1.start(); t2.start(); t1.join(); t2.join()

    assert [r for _, r in outcomes] == ['ok', 'ok']
    with db_transaction() as conn:
        assert len(service.open_reservations(conn)) == 2
        assert service.tank_summary(conn)[0]['remaining_l'] >= 0.0


def test_start_wash_idempotent_retry(conn_factory):
    with transaction() as conn:
        service.accept_order(conn, USER, accept('RSV-1'))
        r1 = service.start_wash(conn, USER, StartWash(code='RSV-1'))
        assert r1['state'] == '已开洗'
        before = service.tank_summary(conn)[0]
        # 断线重试：再次开洗不报错，也不改变箱容占用
        r2 = service.start_wash(conn, USER, StartWash(code='RSV-1'))
        after = service.tank_summary(conn)[0]
    assert r2['state'] == '已开洗'
    assert before == after


def test_weigh_replaces_reservation_with_actual(conn_factory):
    with transaction() as conn:
        order = service.accept_order(conn, USER, accept('RSV-1'))
        reserved = order['reserved_l']
        service.start_wash(conn, USER, StartWash(code='RSV-1'))
        # 实收低于预留
        weighed = service.weigh_reservation(conn, USER, WeighReservation(code='RSV-1', actual_l=30.0))
        assert weighed['state'] == '已称重' and weighed['actual_l'] == 30.0
        summary = service.tank_summary(conn)
        opens = service.open_reservations(conn)
    assert summary[0]['used_closed_l'] == 30.0
    assert summary[0]['reserved_open_l'] == 0.0
    assert summary[0]['remaining_l'] == 170.0
    assert opens == []
    assert reserved > 30.0


def test_weigh_actual_over_reservation_booked_as_is(conn_factory):
    with transaction() as conn:
        order = service.accept_order(conn, USER, accept('RSV-1'))
        reserved = order['reserved_l']
        service.start_wash(conn, USER, StartWash(code='RSV-1'))
        # 实收超出预留，照实入账
        weighed = service.weigh_reservation(conn, USER,
                                            WeighReservation(code='RSV-1', actual_l=55.0))
        summary = service.tank_summary(conn)
    assert weighed['actual_l'] == 55.0
    assert summary[0]['used_closed_l'] == 55.0
    assert summary[0]['remaining_l'] == 145.0
    assert 55.0 > reserved


def test_weigh_idempotent_retry_no_double_charge(conn_factory):
    with transaction() as conn:
        service.accept_order(conn, USER, accept('RSV-1'))
        service.start_wash(conn, USER, StartWash(code='RSV-1'))
        service.weigh_reservation(conn, USER, WeighReservation(code='RSV-1', actual_l=33.0))
        before = service.tank_summary(conn)[0]
        # 断线重试同一实收：幂等，不重复扣减
        again = service.weigh_reservation(conn, USER, WeighReservation(code='RSV-1', actual_l=33.0))
        after = service.tank_summary(conn)[0]
    assert again['state'] == '已称重'
    assert before == after
    # 用不同实收重提则拒绝，防止篡改已结算数据
    with pytest.raises(HTTPException) as exc, transaction() as conn:
        service.weigh_reservation(conn, USER, WeighReservation(code='RSV-1', actual_l=99.0))
    assert exc.value.status_code == 409


def test_freed_capacity_can_take_next_order(conn_factory):
    with transaction() as conn:
        # 先接一单并以较小实收称重结算，释放出预留空间
        service.accept_order(conn, USER, accept('RSV-1'))
        service.start_wash(conn, USER, StartWash(code='RSV-1'))
        service.weigh_reservation(conn, USER, WeighReservation(code='RSV-1', actual_l=20.0))
        remaining_after = service.tank_summary(conn)[0]['remaining_l']
        # 第二单上界约 42 L，结算后余量 180 L，足够接单
        second = service.accept_order(conn, USER, accept('RSV-2'))
        final = service.tank_summary(conn)[0]
    assert remaining_after == 180.0
    assert second['state'] == '已预留'
    assert final['remaining_l'] == round(180.0 - second['reserved_l'], 4)


def test_full_lifecycle_and_workbench_views(conn_factory):
    with transaction() as conn:
        service.accept_order(conn, USER, accept('RSV-1'))
        service.accept_order(conn, USER, accept('RSV-2'))
        service.start_wash(conn, USER, StartWash(code='RSV-1'))
        service.weigh_reservation(conn, USER, WeighReservation(code='RSV-1', actual_l=35.0))
        opens = service.open_reservations(conn)
        summary = service.tank_summary(conn)
        all_rows = scan(conn, tank_reservations)
    # 工作台：剩余箱容 + 未结预留
    open_codes = {r['code'] for r in opens}
    assert open_codes == {'RSV-2'}
    assert all(r['state'] in ('已预留', '已开洗') for r in opens)
    tank = summary[0]
    assert tank['used_closed_l'] == 35.0
    assert tank['reserved_open_l'] == all_rows[1]['reserved_l']
    assert tank['remaining_l'] == round(
        200.0 - 35.0 - all_rows[1]['reserved_l'], 4)
    assert len(all_rows) == 2


def test_duplicate_order_code_rejected(conn_factory):
    with transaction() as conn:
        service.accept_order(conn, USER, accept('RSV-1'))
    # 独立事务重号：回滚不影响已提交的第一单
    with pytest.raises(HTTPException) as exc, transaction() as conn:
        service.accept_order(conn, USER, accept('RSV-1'))
    assert exc.value.status_code == 409 and '已存在' in exc.value.detail
    with transaction() as conn:
        assert len(scan(conn, tank_reservations)) == 1


def test_unknown_tank_or_bay_rejected(conn_factory):
    with pytest.raises(HTTPException) as exc, transaction() as conn:
        service.accept_order(conn, USER, accept('RSV-1', tank='NOPE'))
    assert exc.value.status_code == 404
    with pytest.raises(HTTPException) as exc, transaction() as conn:
        service.accept_order(conn, USER, accept('RSV-1', bay='BAY-Z'))
    assert exc.value.status_code == 404


def test_register_duplicate_tank_rejected(conn_factory):
    with pytest.raises(HTTPException) as exc, transaction() as conn:
        service.register_tank(conn, USER, RegisterTank(code='TANK-1', capacity_l=10.0))
    assert exc.value.status_code == 409 and '已存在' in exc.value.detail


def test_weigh_without_reservation_rejected(conn_factory):
    with pytest.raises(HTTPException) as exc, transaction() as conn:
        service.weigh_reservation(conn, USER, WeighReservation(code='GHOST', actual_l=1.0))
    assert exc.value.status_code == 404
