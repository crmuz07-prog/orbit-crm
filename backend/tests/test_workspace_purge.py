from fastapi.testclient import TestClient

from tests.conftest import bearer

Headers = dict[str, str]


def _company_with_records(client: TestClient, superadmin: Headers, name: str, email: str) -> tuple[str, Headers]:
    company = client.post("/api/admin/companies", headers=superadmin, json={"name": name, "owner": {"full_name": "O", "email": email, "password": "temp-pass-123"}}).json()
    owner = bearer(client.post("/api/auth/login", json={"email": email, "password": "temp-pass-123"}).json())
    firm = client.post("/api/companies", headers=owner, json={"name": f"{name} client"}).json()
    contact = client.post("/api/contacts", headers=owner, json={"first_name": "Eve", "company_id": firm["id"]}).json()
    stage = client.get("/api/stages", headers=owner).json()[0]
    deal = client.post("/api/deals", headers=owner, json={"title": "Pilot", "stage_id": stage["id"], "contact_id": contact["id"], "company_id": firm["id"]}).json()
    client.post("/api/activities", headers=owner, json={"type": "task", "subject": "Call back", "deal_id": deal["id"]})
    return company["id"], owner


def test_clearing_a_company_deletes_only_its_records(client: TestClient, superadmin: Headers) -> None:
    target, owner = _company_with_records(client, superadmin, "Paket", "o@paket.uz")
    other, other_owner = _company_with_records(client, superadmin, "Other", "o@other.uz")
    client.post(f"/api/admin/companies/{target}/payments", headers=superadmin, json={"amount": 100, "months": 1})

    before = client.get(f"/api/admin/companies/{target}/records", headers=superadmin).json()
    assert before["contacts"] == 1 and before["companies"] == 1 and before["deals"] == 1 and before["activities"] >= 1

    wrong = client.post(f"/api/admin/companies/{target}/clear", headers=superadmin, json={"confirm_name": "Other"})
    assert wrong.status_code == 400 and wrong.json()["code"] == "confirm_mismatch"

    cleared = client.post(f"/api/admin/companies/{target}/clear", headers=superadmin, json={"confirm_name": "Paket"}).json()
    assert cleared == before
    assert all(v == 0 for v in client.get(f"/api/admin/companies/{target}/records", headers=superadmin).json().values())

    # Everything the superadmin manages stays: the owner still signs in, the pipeline and the payment are there.
    assert client.post("/api/auth/login", json={"email": "o@paket.uz", "password": "temp-pass-123"}).status_code == 200
    assert len(client.get("/api/stages", headers=owner).json()) == 14  # deal and client pipelines
    assert len(client.get(f"/api/admin/companies/{target}/payments", headers=superadmin).json()) == 1
    # The other company is untouched.
    assert client.get(f"/api/admin/companies/{other}/records", headers=superadmin).json()["deals"] == 1
    assert len(client.get("/api/contacts", headers=other_owner).json()) == 1


def test_clearing_is_superadmin_only(client: TestClient, superadmin: Headers, auth: Headers) -> None:
    target, _ = _company_with_records(client, superadmin, "Paket", "o@paket.uz")
    assert client.post(f"/api/admin/companies/{target}/clear", headers=auth, json={"confirm_name": "Paket"}).status_code == 403
    assert client.get(f"/api/admin/companies/{target}/records", headers=auth).status_code == 403


def test_deleting_a_company_removes_it_and_its_own_logins(client: TestClient, superadmin: Headers) -> None:
    target, _ = _company_with_records(client, superadmin, "Paket", "o@paket.uz")
    other, _ = _company_with_records(client, superadmin, "Other", "o@other.uz")
    client.post(f"/api/admin/companies/{target}/payments", headers=superadmin, json={"amount": 100, "months": 1})
    shared = client.post("/api/admin/users", headers=superadmin, json={"full_name": "Both", "email": "both@x.uz", "password": "temp-pass-123", "workspace_id": target}).json()
    client.post(f"/api/admin/users/{shared['id']}/memberships", headers=superadmin, json={"workspace_id": other, "role": "member"})

    assert client.post(f"/api/admin/companies/{target}/delete", headers=superadmin, json={"confirm_name": "Nope"}).json()["code"] == "confirm_mismatch"
    deleted = client.post(f"/api/admin/companies/{target}/delete", headers=superadmin, json={"confirm_name": "Paket"}).json()
    assert deleted["users_deleted"] == 1 and deleted["records"]["deals"] == 1

    assert [c["name"] for c in client.get("/api/admin/companies", headers=superadmin).json()] == ["Other"]
    emails = {u["email"] for u in client.get("/api/admin/users", headers=superadmin).json()}
    assert "o@paket.uz" not in emails and {"both@x.uz", "o@other.uz", "root@orbit-ops.com"} <= emails
    assert client.post("/api/auth/login", json={"email": "o@paket.uz", "password": "temp-pass-123"}).status_code == 401
    assert client.get("/api/admin/payments", headers=superadmin).json() == []
    assert client.get(f"/api/admin/companies/{other}/records", headers=superadmin).json()["deals"] == 1


def test_deleting_is_superadmin_only(client: TestClient, superadmin: Headers, auth: Headers) -> None:
    target, _ = _company_with_records(client, superadmin, "Paket", "o@paket.uz")
    assert client.post(f"/api/admin/companies/{target}/delete", headers=auth, json={"confirm_name": "Paket"}).status_code == 403
