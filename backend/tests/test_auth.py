from conftest import APIClient


def test_login_and_me(client: APIClient, auth_headers: dict[str, str]) -> None:
    response = client.get("/api/auth/me", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "admin@example.com"
    assert data["is_admin"] is True


def test_login_rejects_bad_password(client: APIClient) -> None:
    response = client.post(
        "/api/auth/login",
        data={"username": "admin@example.com", "password": "wrong"},
    )

    assert response.status_code == 401
