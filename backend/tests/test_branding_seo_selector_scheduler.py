from __future__ import annotations

from pathlib import Path


def test_branding_seo_selector_upload_gate_and_automation_pipeline(client):
    # 1. Branding package + PNG asset generation + email check
    brand_resp = client.post(
        "/api/branding/generate",
        json={
            "niche": "AI Engineering & Automation",
            "target_audience": "Developers",
            "tone": "Practical",
            "preferred_keywords": ["ai", "python"],
        },
    )
    assert brand_resp.status_code == 200
    brand = brand_resp.json()
    assert brand["handle"].startswith("@")
    assert Path(brand["logo_path"]).exists()
    assert Path(brand["banner_path"]).exists()
    assert Path(brand["thumbnail_template_path"]).exists()
    assert all(e["verified_ownership"] is False for e in brand["email_check_results"])

    # 2. Sample kit + 12-step automation run (must pause at awaiting_approval because default policy is approval_required)
    assert client.post("/api/drive/generate-sample-kit").status_code == 200

    run_resp = client.post("/api/automation/run-now")
    assert run_resp.status_code == 200
    run_data = run_resp.json()
    assert run_data["status"] == "awaiting_approval"
    assert run_data["selected_asset_id"] is not None
    assert run_data["created_version_id"] is not None
    assert run_data["upload_job_id"] is not None

    # 3. SEO history versioning check
    asset_id = run_data["selected_asset_id"]
    seo2_resp = client.post(
        "/api/seo/generate",
        json={"asset_id": asset_id, "existing_title": "bad", "existing_description": "short"},
    )
    assert seo2_resp.status_code == 200
    assert seo2_resp.json()["seo_version"] == 2
    assert seo2_resp.json()["previous_title"] == "bad"

    hist_resp = client.get(f"/api/seo/assets/{asset_id}/history")
    assert len(hist_resp.json()) == 2

    # 4. Authorizing upload without YouTube OAuth fails gracefully with clear recovery action
    auth_resp = client.post(
        f"/api/youtube/uploads/{run_data['upload_job_id']}/authorize",
        json={"authorized_by": "owner", "execute_now": True},
    )
    assert auth_resp.status_code == 200
    job = auth_resp.json()
    assert job["status"] == "failed"
    assert job["recovery_action"] is not None

    # 5. Capabilities & policy stop control
    cap = client.get("/api/capabilities").json()
    assert cap["ffmpeg_available"] is True
    stop = client.post("/api/automation/stop").json()
    assert stop["stopped"] is True
