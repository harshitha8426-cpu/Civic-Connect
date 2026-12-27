"""Base class for SQLAlchemy models with GIS support."""

from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

# Create the base class
Base = declarative_base()

# Mixin for UUID primary key support
def as_uuid():
    """Helper for UUID primary key columns."""
    return PG_UUID(as_uuid=True)