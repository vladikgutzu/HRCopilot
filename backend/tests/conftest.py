from unittest.mock import Mock

import pytest
from sqlalchemy.exc import OperationalError


@pytest.fixture
def db() -> Mock:
    return Mock()


@pytest.fixture
def unavailable_db(db: Mock) -> Mock:
    db.execute.side_effect = OperationalError("SELECT 1", {}, Exception("database unavailable"))
    return db
