"""A client card handed to another rep brings its people, deals, notes and tasks along (they stay owned by the admin)."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from tests.test_access import user_id

Headers = dict[str, str]


def test_reassigned_card_shows_its_linked_records(client: TestClient, auth: Headers, add_member: Callable[..., Headers]) -> None:
    rep = add_member("ozod@a.com")
    card = client.post("/api/companies", headers=auth, json={"name": "Hilol"}).json()
    person = client.post("/api/contacts", headers=auth, json={"first_name": "Ali", "last_name": "", "company_id": card["id"]}).json()
    note = client.post("/api/activities", headers=auth, json={"type": "note", "subject": "30 min", "contact_id": person["id"]}).json()
    other = client.post("/api/activities", headers=auth, json={"type": "note", "subject": "boshqa"}).json()
    assert client.get(f"/api/contacts/{person['id']}", headers=rep).status_code == 404

    client.patch(f"/api/companies/{card['id']}", headers=auth, json={"owner_id": user_id(client, rep)})
    assert [c["id"] for c in client.get("/api/contacts", headers=rep).json()] == [person["id"]]
    notes = [a["id"] for a in client.get("/api/activities", headers=rep).json()]
    assert note["id"] in notes and other["id"] not in notes
    assert client.patch(f"/api/contacts/{person['id']}", headers=rep, json={"phone": "+998901234567"}).status_code == 200
    assert client.get(f"/api/activities/{other['id']}", headers=rep).status_code == 404
