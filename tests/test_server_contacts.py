"""HTTP-level tests for the contacts API, including route-ordering regressions.

Unlike a plain function-call smoke test, going through TestClient exercises Starlette's
actual URL routing — the thing that broke when /api/contacts/{contact_id} (a 1-segment
wildcard) was registered before /api/contacts/queue and silently swallowed it.
"""

from __future__ import annotations

import time
from typing import Any

import server


def _wait_for_job(client: Any, job_id: str, timeout: float = 5.0) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = client.get(f"/api/contacts/queue/{job_id}").json()["job"]
        if job["status"] in ("done", "error"):
            return job
        time.sleep(0.02)
    raise TimeoutError(f"job {job_id} did not finish in time")


def test_contacts_queue_route_is_not_shadowed_by_contact_id_route(client: Any) -> None:
    """Regression test: GET /api/contacts/queue must not be captured by
    GET /api/contacts/{contact_id} (which would 404 treating "queue" as an id)."""
    response = client.get("/api/contacts/queue")
    assert response.status_code == 200
    assert response.json() == {"jobs": []}


def test_contacts_queue_job_routes_are_not_shadowed(client: Any) -> None:
    response = client.get("/api/contacts/queue/does-not-exist")
    assert response.status_code == 404

    response = client.delete("/api/contacts/queue/does-not-exist")
    assert response.status_code == 404


def test_queue_contact_extract_creates_pending_contact_and_job(client: Any, monkeypatch: Any) -> None:
    monkeypatch.setattr(
        server,
        "extract_contact",
        lambda *a, **k: {
            "first_name": "Ada", "last_name": "Lovelace", "emails": [], "phones": [],
            "websites": [], "profile_urls": [], "organization_category": "", "subcategory": "",
            "general_info": "",
        },
    )

    response = client.post("/api/contacts/queue/extract", json={"text": "met at a meetup"})
    assert response.status_code == 200
    data = response.json()
    assert data["contact"]["name_pending"] is True
    assert data["contact"]["first_name"] == ""
    assert data["job"]["status"] == "queued"
    contact_id = data["contact"]["contact_id"]

    # The contact is real and fetchable immediately through the normal contact-detail route.
    get_response = client.get(f"/api/contacts/{contact_id}")
    assert get_response.status_code == 200
    assert get_response.json()["contact"]["contact_id"] == contact_id


def test_queue_contact_extract_requires_text_or_url(client: Any) -> None:
    response = client.post("/api/contacts/queue/extract", json={"text": "", "url": ""})
    assert response.status_code == 400


def test_mutual_friends_surface_only_when_extracted(client: Any, monkeypatch: Any) -> None:
    """mutual_friends should flow through extraction -> background merge -> the contact record,
    staying empty unless the AI actually found a shared connection in the queued text."""
    create = client.post("/api/contacts", json={"first_name": "Priya", "last_name": "Rao"})
    contact_id = create.json()["contact"]["contact_id"]
    assert create.json()["contact"]["mutual_friends"] == []

    monkeypatch.setattr(
        server,
        "extract_contact",
        lambda *a, **k: {
            "first_name": "", "last_name": "", "emails": [], "phones": [], "websites": [],
            "profile_urls": [], "organization_category": "", "subcategory": "", "general_info": "",
            "mutual_friends": ["Jordan Blake"],
        },
    )
    queue_resp = client.post(f"/api/contacts/{contact_id}/outreach/queue", json={"text": "mutual friend Jordan Blake introduced us"})
    job = _wait_for_job(client, queue_resp.json()["job"]["job_id"])
    assert job["status"] == "done"

    updated = client.get(f"/api/contacts/{contact_id}").json()["contact"]
    assert updated["mutual_friends"] == ["Jordan Blake"]


def test_background_merge_fills_in_category_for_an_already_named_contact(client: Any, monkeypatch: Any) -> None:
    """organization_category must be applied on any merge where the contact lacks one yet,
    not only on the first merge of a still-unnamed (name_pending) contact."""
    create = client.post("/api/contacts", json={"first_name": "Priya", "last_name": "Rao"})
    contact_id = create.json()["contact"]["contact_id"]
    assert create.json()["contact"]["organization_category"] == ""

    monkeypatch.setattr(
        server,
        "extract_contact",
        lambda *a, **k: {
            "first_name": "", "last_name": "", "emails": [], "phones": [], "websites": [],
            "profile_urls": [], "organization_category": "tech", "subcategory": "startup",
            "general_info": "", "mutual_friends": [],
        },
    )
    queue_resp = client.post(f"/api/contacts/{contact_id}/outreach/queue", json={"text": "works at a tech startup"})
    job = _wait_for_job(client, queue_resp.json()["job"]["job_id"])
    assert job["status"] == "done"

    updated = client.get(f"/api/contacts/{contact_id}").json()["contact"]
    assert updated["organization_category"] == "tech"
    assert updated["subcategory"] == "startup"


def test_category_backfill_fills_in_missing_categories_from_existing_text(client: Any, monkeypatch: Any) -> None:
    # general_info set directly on creation, so no extraction runs during setup -- only the
    # backfill call itself should ever invoke (the monkeypatched) extract_contact.
    with_text = client.post(
        "/api/contacts", json={"first_name": "Dana", "last_name": "Kim", "general_info": "works at a tech startup"}
    ).json()["contact"]

    no_text = client.post("/api/contacts", json={"first_name": "Omar", "last_name": "Diaz"}).json()["contact"]

    already_categorized = client.post(
        "/api/contacts", json={"first_name": "Lee", "last_name": "Park", "organization_category": "finance"}
    ).json()["contact"]

    monkeypatch.setattr(
        server,
        "extract_contact",
        lambda *a, **k: {
            "first_name": "", "last_name": "", "emails": [], "phones": [], "websites": [],
            "profile_urls": [], "organization_category": "tech", "subcategory": "startup",
            "general_info": "", "mutual_friends": [],
        },
    )

    start = client.post("/api/contacts/categories/backfill")
    assert start.status_code == 200
    assert start.json()["job"]["status"] == "running"

    deadline = time.monotonic() + 5.0
    job = None
    while time.monotonic() < deadline:
        job = client.get("/api/contacts/categories/backfill").json()["job"]
        if job["status"] in ("done", "error"):
            break
        time.sleep(0.02)
    assert job is not None and job["status"] == "done"
    assert job["total"] == 1  # only the contact with stored text and no category qualifies
    assert job["updated"] == 1

    assert client.get(f"/api/contacts/{with_text['contact_id']}").json()["contact"]["organization_category"] == "tech"
    assert client.get(f"/api/contacts/{no_text['contact_id']}").json()["contact"]["organization_category"] == ""
    assert client.get(f"/api/contacts/{already_categorized['contact_id']}").json()["contact"]["organization_category"] == "finance"


def test_contacts_can_be_sorted_by_name_status_and_next_followup(client: Any) -> None:
    client.post("/api/contacts", json={"first_name": "Zoe", "last_name": "Adams", "status": "New", "next_followup": "2026-01-05"})
    client.post("/api/contacts", json={"first_name": "Amy", "last_name": "Zephyr", "status": "Contacted", "next_followup": "2026-03-01"})

    by_name = client.get("/api/contacts?sort_by=Name").json()["contacts"]
    assert [c["last_name"] for c in by_name] == ["Adams", "Zephyr"]

    by_name_desc = client.get("/api/contacts?sort_by=Name&descending=true").json()["contacts"]
    assert [c["last_name"] for c in by_name_desc] == ["Zephyr", "Adams"]

    by_status = client.get("/api/contacts?sort_by=Status").json()["contacts"]
    assert [c["status"] for c in by_status] == ["Contacted", "New"]

    by_followup = client.get("/api/contacts?sort_by=Next follow-up").json()["contacts"]
    assert [c["last_name"] for c in by_followup] == ["Adams", "Zephyr"]

    by_followup_desc = client.get("/api/contacts?sort_by=Next follow-up&descending=true").json()["contacts"]
    assert [c["last_name"] for c in by_followup_desc] == ["Zephyr", "Adams"]


def test_contact_crud_routes_still_work_alongside_queue_routes(client: Any) -> None:
    create = client.post("/api/contacts", json={"first_name": "Grace", "last_name": "Hopper"})
    assert create.status_code == 200
    contact_id = create.json()["contact"]["contact_id"]

    get_resp = client.get(f"/api/contacts/{contact_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["contact"]["first_name"] == "Grace"

    delete_resp = client.delete(f"/api/contacts/{contact_id}")
    assert delete_resp.status_code == 200
    assert client.get(f"/api/contacts/{contact_id}").status_code == 404
