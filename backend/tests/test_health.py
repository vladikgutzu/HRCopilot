from unittest.mock import Mock

from fastapi import Response

from app.api.routes.health import health


def test_health_reports_ready(db: Mock) -> None:
    http_response = Response()
    response = health(http_response, db)

    assert http_response.status_code == 200
    assert response.model_dump() == {"status": "ok", "database": "ok"}
    db.execute.assert_called_once()


def test_health_reports_database_failure(
    unavailable_db: Mock,
) -> None:
    http_response = Response()
    response = health(http_response, unavailable_db)

    assert http_response.status_code == 503
    assert response.model_dump() == {"status": "degraded", "database": "unavailable"}
