"""Grant one Supabase account teacher access to the synthetic demo course (990000101).

Usage: py scripts/seed_demo_membership.py you@example.com
Requires SUPABASE_SERVICE_ROLE_KEY and CANVAS_BASE_URL in .env, and the grading
server must run with EDUCONNECT_LOCAL_MOCK_GRADE=1. Revoke afterwards with:
       py scripts/seed_demo_membership.py you@example.com --revoke
Wipe stored AI grades, rubrics and assignment chunks for the demo courses
(they re-index on the next grade) with:
       py scripts/seed_demo_membership.py --reset
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from grading_server.utils.authz import trusted_lms_host  # noqa: E402
from grading_server.utils.supabase_client import service_role_client  # noqa: E402

DEMO_COURSES = ("990000101",)


def reset_demo_data() -> None:
    from grading_server.ingest_service import assignment_scope_key

    sb = service_role_client()
    for course in DEMO_COURSES:
        ids = {
            r["assignment_id"]
            for t in ("rubric_criteria", "course_material_chunks", "grading_results")
            for r in sb.table(t).select("assignment_id").eq("course_id", course).execute().data or []
            if r.get("assignment_id") and not str(r["assignment_id"]).startswith("course:")
        }
        # Same scope as ingest_service.delete_assignment_data; shared course-file chunks are kept.
        for aid in sorted(ids):
            sb.table("exemplars").delete().eq("assignment_id", aid).eq("course_id", course).execute()
            sb.table("course_material_chunks").delete().eq("assignment_id", aid).eq("course_id", course).is_(
                "canvas_file_id", "null"
            ).execute()
            sb.table("rubric_criteria").delete().eq("assignment_id", aid).eq("course_id", course).execute()
            sb.table("assignment_embedding_meta").delete().eq("scope_key", assignment_scope_key(course, aid)).execute()
        graded = sb.table("grading_results").delete().eq("course_id", course).execute().data or []
        print(f"course {course}: cleared {len(ids)} assignments, {len(graded)} saved grades")


def main() -> None:
    if "--reset" in sys.argv:
        reset_demo_data()
        return
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    email = sys.argv[1].strip().lower()
    host = trusted_lms_host()
    if not host:
        sys.exit("CANVAS_BASE_URL is not set in .env")
    sb = service_role_client()

    user = next((u for u in sb.auth.admin.list_users(per_page=1000) if (u.email or "").lower() == email), None)
    if not user:
        sys.exit(f"No Supabase account found for {email}; sign up in the app first.")

    if "--revoke" in sys.argv:
        now = datetime.now(timezone.utc).isoformat()
        sb.table("memberships").update({"revoked_at": now}).eq("user_id", user.id).in_(
            "course_id", list(DEMO_COURSES)
        ).is_("revoked_at", "null").execute()
        print(f"Revoked demo courses for {email}")
        return

    sb.rpc(
        "upsert_my_canvas_memberships",
        {"p_user_id": user.id, "p_lms_host": host, "p_rows": [{"course_id": c, "role": "teacher"} for c in DEMO_COURSES]},
    ).execute()
    print(f"{email} is now teacher of demo courses {', '.join(DEMO_COURSES)} on {host}")


if __name__ == "__main__":
    main()
