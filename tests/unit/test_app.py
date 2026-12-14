from app.main import create_app


def test_contract_route_index_is_complete():
    app = create_app()
    paths = set(app.openapi()["paths"])
    expected = {
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/me",
        "/api/v1/auth/change-password",
        "/api/v1/users",
        "/api/v1/users/{user_id}",
        "/api/v1/users/{user_id}/status",
        "/api/v1/payments",
        "/api/v1/payments/my",
        "/api/v1/payments/reports/summary",
        "/api/v1/payments/{payment_id}",
        "/api/v1/payments/{payment_id}/receipt",
        "/api/v1/events",
        "/api/v1/events/upcoming",
        "/api/v1/events/{event_id}",
    }
    assert expected.issubset(paths)
