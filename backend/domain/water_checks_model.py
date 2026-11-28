from sqlalchemy import Boolean, CheckConstraint, Column, Float, ForeignKey, Integer, JSON, String, Table

from core.db import metadata


water_checks = Table('water_checks', metadata,
    Column('code', String(64), primary_key=True),
    Column('bay', String(160), ForeignKey('wash_bays.code'), nullable=False),
    Column('expected_l', Float, nullable=False),
    Column('actual_l', Float, nullable=False),
    Column('cloud_ntu', Float, nullable=False),
    Column('baseline', Boolean, nullable=False),
    CheckConstraint('expected_l > 0'),
    CheckConstraint('actual_l >= 0'),
    CheckConstraint('cloud_ntu >= 0'),
)
