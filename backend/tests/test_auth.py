"""Authentication and ownership: a learner can only read and write their own data."""

import time

import pytest

from app.core.security import create_token, read_token

pytestmark = pytest.mark.auth
B = "/api/v1"


def _reg(client, sid="S001", email="s1@example.com", pw="correct-horse"):
    return client.post(f"{B}/auth/register", json={"student_id": sid, "full_name": "Test User", "email": email, "password": pw})


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_login_me(client, db_session):
    r = _reg(client)
    assert r.status_code == 200
    tok = r.json()["data"]["token"]
    assert client.get(f"{B}/auth/me", headers=_auth(tok)).json()["data"]["student_id"] == "S001"
    assert _reg(client).status_code == 409  # duplicate
    ok = client.post(f"{B}/auth/login", json={"student_id": "S001", "password": "correct-horse"})
    assert ok.status_code == 200 and ok.json()["data"]["token"]
    bad = client.post(f"{B}/auth/login", json={"student_id": "S001", "password": "wrong-password"})
    assert bad.status_code == 401
    assert client.post(f"{B}/auth/login", json={"student_id": "nobody", "password": "x"}).status_code == 401


def test_weak_password_and_bad_email_rejected(client, db_session):
    assert _reg(client, pw="short").status_code == 422
    assert _reg(client, sid="S002", email="not-an-email").status_code == 422


def test_login_rate_limited(client, db_session):
    _reg(client, sid="S003", email="s3@example.com")
    codes = [client.post(f"{B}/auth/login", json={"student_id": "S003", "password": "nope-nope"}).status_code for _ in range(7)]
    assert codes[:5] == [401] * 5 and codes[-1] == 429
    # even the right password is refused while locked out
    assert client.post(f"{B}/auth/login", json={"student_id": "S003", "password": "correct-horse"}).status_code == 429


def test_no_token_is_401_and_other_learner_is_403(client, db_session):
    from app.content.seed_data import seed_initial_content

    seed_initial_content(db_session)
    a = _reg(client, sid="A001", email="a@example.com").json()["data"]
    b = _reg(client, sid="B001", email="b@example.com").json()["data"]
    ta, tb = a["token"], b["token"]
    aid, bid = a["learner"]["id"], b["learner"]["id"]

    assert client.get(f"{B}/learners/{aid}/report").status_code == 401
    assert client.get(f"{B}/learners/{aid}/report", headers=_auth("garbage")).status_code == 401
    assert client.get(f"{B}/learners/{aid}/report", headers=_auth(ta)).status_code == 200
    for path in ("report", "mastery", "attempts", "profile"):
        assert client.get(f"{B}/learners/{bid}/{path}", headers=_auth(ta)).status_code == 403

    # writes: a body that names another learner is refused; omitting it uses the token's identity
    body = {"learner_id": bid, "problem_id": 1, "code": "<form></form>", "language": "html"}
    assert client.post(f"{B}/execution/submit", json=body, headers=_auth(ta)).status_code == 403
    mine = client.post(f"{B}/execution/submit", json={**body, "learner_id": aid}, headers=_auth(ta))
    assert mine.status_code == 200
    assert client.get(f"{B}/learners/{bid}/attempts", headers=_auth(tb)).json()["data"]["total"] == 0
    assert client.get(f"{B}/learners/{aid}/attempts", headers=_auth(ta)).json()["data"]["total"] == 1
    assert client.get(f"{B}/execution/history/{aid}", headers=_auth(tb)).status_code == 403
    assert client.post(f"{B}/assessments/sessions", json={"learner_id": aid}, headers=_auth(tb)).status_code == 403


def test_token_tamper_and_expiry():
    tok = create_token(7)
    assert read_token(tok) == 7
    body, sig = tok.split(".")
    assert read_token(body + "." + sig[:-2] + "AA") is None
    forged = create_token(8).split(".")[0] + "." + sig
    assert read_token(forged) is None
    assert read_token(create_token(7, minutes=-1)) is None
    assert read_token("not-a-token") is None


def test_public_endpoints_still_open(client, db_session):
    assert client.get(f"{B}/health").status_code == 200
    assert client.get(f"{B}/problems").status_code == 200
