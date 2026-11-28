from sqlalchemy import Boolean, CheckConstraint, Column, Float, ForeignKey, Integer, JSON, String, Table

from core.db import metadata


water_handoffs = Table('water_handoffs', metadata,
    Column('code', String(64), primary_key=True),
    Column('ticket', String(160), ForeignKey('overflow_cards.code'), nullable=False, unique=True),
    Column('full_bucket', String(160), nullable=False),
    Column('empty_code', String(160), nullable=False),
    Column('receiver', String(160), nullable=False),
)
