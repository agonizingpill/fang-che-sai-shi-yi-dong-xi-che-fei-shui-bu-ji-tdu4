import os
import sys
import tempfile

# 必须在导入 core.* 之前就绪
_db_fd, _db_path = tempfile.mkstemp(suffix='.db', prefix='waste_tanks_test_')
os.environ['DATABASE_URL'] = 'sqlite:///' + _db_path
os.environ['REDIS_URL'] = 'redis://localhost:6399/15'
os.environ['JWT_SECRET'] = 'test-secret'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402

from core import db as db_module  # noqa: E402
from core.db import metadata  # noqa: E402
from domain.wash_bays_model import wash_bays  # noqa: E402
from domain.waste_tanks_model import waste_tanks  # noqa: E402
from domain.water_checks_model import water_checks  # noqa: E402


def _make_engine():
    eng = create_engine(
        os.environ['DATABASE_URL'],
        connect_args={'check_same_thread': False, 'timeout': 30},
    )

    @event.listens_for(eng, 'connect')
    def _pragma(dbapi_conn, _record):
        cur = dbapi_conn.cursor()
        cur.execute('PRAGMA journal_mode=WAL')
        cur.execute('PRAGMA busy_timeout=30000')
        cur.close()

    return eng


@pytest.fixture()
def conn_factory():
    engine = _make_engine()
    # 让 core.db.transaction() 与测试使用同一具配置的引擎
    db_module.engine = engine
    metadata.drop_all(engine)
    metadata.create_all(engine)
    with engine.begin() as c:
        c.execute(wash_bays.insert().values(code='BAY-P', tarp='LINER-07',
                                            rated_l=240, rubber_intact=True))
        c.execute(wash_bays.insert().values(code='BAY-R', tarp='LINER-12',
                                            rated_l=175, rubber_intact=False))
        c.execute(waste_tanks.insert().values(code='TANK-1', capacity_l=200.0))
        # BAY-P 已签桶样：actual ≈ 0.95 * expected，带小幅噪声
        base = [
            (38.0, 36.1), (39.0, 37.2), (40.0, 38.1), (41.0, 39.0), (42.0, 39.9),
            (43.0, 40.8), (44.0, 41.7), (40.5, 38.5), (41.5, 39.4), (42.5, 40.3),
            (38.5, 36.5), (39.5, 37.6),
        ]
        for i, (expected, actual) in enumerate(base):
            c.execute(water_checks.insert().values(
                code=f'WC-B{i}', bay='BAY-P', expected_l=expected, actual_l=actual,
                cloud_ntu=12.0, baseline=True))
    yield engine
    engine.dispose()
