from conftest import APIClient


def test_provider_crud(client: APIClient, auth_headers: dict[str, str]) -> None:
    create_response = client.post(
        "/api/providers",
        headers=auth_headers,
        json={
            "name": "Jane Clinician",
            "npi": "1234567890",
            "license_number": "TX-123",
            "license_state": "TX",
            "specialty": "Behavioral Health",
        },
    )
    assert create_response.status_code == 201
    provider_id = create_response.json()["id"]

    list_response = client.get("/api/providers", headers=auth_headers)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    update_response = client.patch(
        f"/api/providers/{provider_id}",
        headers=auth_headers,
        json={"specialty": "Psychiatry"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["specialty"] == "Psychiatry"

    delete_response = client.delete(f"/api/providers/{provider_id}", headers=auth_headers)
    assert delete_response.status_code == 204
