from sqlalchemy import Boolean, CheckConstraint, Column, Float, ForeignKey, Integer, JSON, String, Table

from core.db import metadata


overflow_cards = Table('overflow_cards', metadata,
    Column('code', String(64), primary_key=True),
    Column('reading', String(160), ForeignKey('water_checks.code'), nullable=False),
    Column('distance', Float, nullable=False),
    Column('cutoff', Float, nullable=False),
    Column('state', String(160), nullable=False),
    Column('token', String(64), nullable=False, unique=True),
)
