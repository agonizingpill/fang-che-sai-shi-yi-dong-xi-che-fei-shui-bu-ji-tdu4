from sqlalchemy import CheckConstraint, Column, Float, ForeignKey, JSON, String, Table

from core.db import metadata


# 几个洗车工位共用的废水箱
waste_tanks = Table('waste_tanks', metadata,
    Column('code', String(64), primary_key=True),
    Column('capacity_l', Float, nullable=False),
    CheckConstraint('capacity_l > 0'),
)

# 一单洗车从接单预留到称重结算的全过程
tank_reservations = Table('tank_reservations', metadata,
    Column('code', String(64), primary_key=True),
    Column('tank', String(64), ForeignKey('waste_tanks.code'), nullable=False),
    Column('bay', String(160), ForeignKey('wash_bays.code'), nullable=False),
    Column('planned_l', Float, nullable=False),
    Column('reserved_l', Float, nullable=False),
    Column('actual_l', Float, nullable=True),
    Column('state', String(32), nullable=False),
    Column('forecast', JSON, nullable=False),
    CheckConstraint('planned_l > 0'),
    CheckConstraint('reserved_l >= 0'),
    CheckConstraint('actual_l IS NULL OR actual_l >= 0'),
    CheckConstraint("state IN ('已预留', '已开洗', '已称重')"),
)
