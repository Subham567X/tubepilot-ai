from __future__ import annotations

from pathlib import Path
from PIL import Image


def test_multilingual_branding_seo_and_visual_studios(client):
    # 1. Multilingual Branding (Bengali, Hindi, English) + localization edit
    brand_resp = client.post(
        "/api/branding/generate",
        json={
            "niche": "AI Engineering & Creator Automation",
            "target_audience": "Creators & Developers",
            "tone": "Futuristic and Clear",
            "preferred_keywords": ["ai", "automation"],
            "languages": ["bn", "hi", "en"],
        },
    )
    assert brand_resp.status_code == 200
    brand = brand_resp.json()
    assert set(brand["localized_content"].keys()) == {"bn", "hi", "en"}
    assert "bn" in brand["languages"]

    patch_resp = client.patch(
        f"/api/branding/profiles/{brand['id']}/localization/bn",
        json={"tagline": "আপনার চ্যানেল, আপনার এআই, আপনার উন্নতি"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["localized_content"]["bn"]["tagline"] == "আপনার চ্যানেল, আপনার এআই, আপনার উন্নতি"

    # 2. Thumbnail Studio (3 A/B variations at 1280x720)
    thumb_resp = client.post(
        "/api/studio/thumbnails",
        json={
            "topic": "YouTube Automation",
            "headline_text": "AI WORKFLOW",
            "sub_text": "2026",
            "language": "bn",
            "variations": 3,
        },
    )
    assert thumb_resp.status_code == 200
    thumbs = thumb_resp.json()
    assert len(thumbs) == 3
    with Image.open(thumbs[0]["file_path"]) as im:
        assert im.size == (1280, 720)

    # 3. Logo Studio (transparent 512x512 RGBA + prompt)
    logo_resp = client.post(
        "/api/studio/logos",
        json={
            "channel_name": "TubePilot AI",
            "niche_style": "modern_tech",
            "layout": "badge",
            "transparent_bg": True,
        },
    )
    assert logo_resp.status_code == 200
    logo = logo_resp.json()
    assert logo["transparent_bg"] is True
    assert logo["prompt_used"]
    with Image.open(logo["file_path"]) as im:
        assert im.size == (512, 512)
        assert im.mode == "RGBA"

    # 4. Banner Studio (2560x1440)
    banner_resp = client.post(
        "/api/studio/banners",
        json={
            "channel_name": "TubePilot AI",
            "tagline": "Your Channel. Your AI. Your Growth.",
            "language": "hi",
            "show_safe_guides": True,
        },
    )
    assert banner_resp.status_code == 200
    banner = banner_resp.json()
    with Image.open(banner["file_path"]) as im:
        assert im.size == (2560, 1440)


def test_three_way_reedit_comparison_multilingual_seo_and_15_step_scheduler(client):
    assert client.post("/api/drive/generate-sample-kit").status_code == 200
    assets = client.get("/api/drive/assets?media_type=video").json()
    target = next(a for a in assets if not a["is_duplicate"])

    # Create two edited versions to test 3-way comparison (Original vs Previous Edit vs New AI Edit)
    assert client.post(f"/api/videos/assets/{target['id']}/edit", json={"editing_style": "clean_tech"}).status_code == 200
    assert client.post(f"/api/videos/assets/{target['id']}/edit", json={"editing_style": "energetic_yt"}).status_code == 200

    comp_resp = client.get(f"/api/videos/assets/{target['id']}/comparison")
    assert comp_resp.status_code == 200
    comp = comp_resp.json()
    assert comp["total_versions"] == 2
    assert comp["previous_edit"]["version_number"] == 1
    assert comp["new_edit"]["version_number"] == 2

    # Multilingual SEO (bn + hi + en)
    seo_resp = client.post(
        "/api/seo/generate",
        json={"asset_id": target["id"], "languages": ["bn", "hi", "en"]},
    )
    assert seo_resp.status_code == 200
    seo = seo_resp.json()
    assert set(seo["localized_seo"].keys()) == {"bn", "hi", "en"}
    assert len(seo["primary_keywords"]) > 0
    assert len(seo["long_tail_keywords"]) > 0
    assert len(seo["chapters"]) >= 3

    # Pause & Resume automation schedule
    res_resume = client.post("/api/automation/resume")
    assert res_resume.status_code == 200
    assert res_resume.json()["enabled"] is True

    res_pause = client.post("/api/automation/pause")
    assert res_pause.status_code == 200
    assert res_pause.json()["enabled"] is False
