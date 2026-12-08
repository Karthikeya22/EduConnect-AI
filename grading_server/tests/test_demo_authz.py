"""Local demo courses: any signed-in account gets the DB membership RLS needs, once per user+course."""
from types import SimpleNamespace

import pytest
from flask import Flask

import grading_server.utils.authz as authz


@pytest.fixture
def ctx(monkeypatch):
    calls = []
    monkeypatch.setenv("EDUCONNECT_LOCAL_MOCK_GRADE", "1")
    monkeypatch.setattr(authz, "_bearer", lambda: "tok")
    monkeypatch.setattr(authz, "verify_access_token", lambda t: SimpleNamespace(user_id="u-new", access_token=t))
    monkeypatch.setattr(authz, "user_scoped_client", lambda t: "client")
    monkeypatch.setattr(authz, "_ensure_membership_for_rls", lambda u, c, r: calls.append((u, c, r)) or "host")
    authz._demo_memberships.clear()
    app = Flask(__name__)
    return app, calls


def _call(app, params, scope="assignment"):
    with app.test_request_context("/x", query_string=params):
        return authz._authorize(scope)


def test_demo_course_grants_membership_once(ctx):
    app, calls = ctx
    assert _call(app, {"course_id": "990000101", "assignment_id": "canvas-assign-1"}) == "client"
    _call(app, {"course_id": "990000101", "assignment_id": "canvas-assign-2"})
    assert calls == [("u-new", "990000101", "teacher")]


def test_flag_off_never_grants(ctx, monkeypatch):
    app, calls = ctx
    monkeypatch.delenv("EDUCONNECT_LOCAL_MOCK_GRADE")
    with pytest.raises(authz.AuthError):
        _call(app, {"course_id": "990000101", "assignment_id": "canvas-assign-1"})
    assert calls == []


@pytest.mark.parametrize("course", ["101", "102", "2081428"])
def test_real_looking_course_ids_are_never_auto_granted(ctx, course):
    app, calls = ctx
    with pytest.raises(authz.AuthError):
        _call(app, {"course_id": course, "assignment_id": "canvas-assign-1"})
    assert calls == []
