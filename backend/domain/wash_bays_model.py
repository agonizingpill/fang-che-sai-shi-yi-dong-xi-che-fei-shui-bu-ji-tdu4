from sqlalchemy import Boolean, CheckConstraint, Column, Float, ForeignKey, Integer, JSON, String, Table

from core.db import metadata


wash_bays = Table('wash_bays', metadata,
    Column('code', String(64), primary_key=True),
    Column('tarp', String(160), nullable=False),
    Column('rated_l', Float, nullable=False),
    Column('rubber_intact', Boolean, nullable=False),
    CheckConstraint('rated_l > 0'),
)
