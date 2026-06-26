from conftest import APIClient


def test_patient_crud(client: APIClient, auth_headers: dict[str, str]) -> None:
    create_response = client.post(
        "/api/patients",
        headers=auth_headers,
        json={
            "first_name": "Alex",
            "last_name": "Patient",
            "date_of_birth": "1990-01-01",
            "member_id": "M-001",
        },
    )
    assert create_response.status_code == 201
    patient_id = create_response.json()["id"]

    list_response = client.get("/api/patients", headers=auth_headers)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    update_response = client.patch(
        f"/api/patients/{patient_id}",
        headers=auth_headers,
        json={"last_name": "Updated"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["last_name"] == "Updated"

    delete_response = client.delete(f"/api/patients/{patient_id}", headers=auth_headers)
    assert delete_response.status_code == 204
