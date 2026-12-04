from __future__ import annotations

from pathlib import Path


def test_full_video_analysis_and_non_destructive_ffmpeg_editing(client):
    kit = client.post("/api/drive/generate-sample-kit")
    assert kit.status_code == 200

    assets = client.get("/api/drive/assets?media_type=video").json()
    non_dup_videos = [a for a in assets if not a["is_duplicate"]]
    assert len(non_dup_videos) >= 2

    target = next(v for v in non_dup_videos if "workflow_demo" in v["original_name"])
    orig_bytes = Path(target["local_path"]).read_bytes()

    # 1. Deep analysis
    analysis_resp = client.post(f"/api/videos/assets/{target['id']}/analyze")
    assert analysis_resp.status_code == 200
    analysis = analysis_resp.json()
    assert analysis["overall_score"] > 0
    assert len(analysis["silence_segments"]) >= 1
    assert analysis["copyright_risk_level"] == "low"

    # 2. Edit standard 16:9 version
    edit_resp = client.post(
        f"/api/videos/assets/{target['id']}/edit",
        json={
            "editing_style": "energetic_yt",
            "aspect_ratio": "16:9",
            "trim_silences": True,
            "enhance_audio": True,
            "color_correct": True,
            "add_intro_outro": True,
            "generate_subtitles": True,
            "generate_thumbnail": True,
            "make_short": False,
        },
    )
    assert edit_resp.status_code == 200
    v1 = edit_resp.json()
    assert Path(v1["file_path"]).exists()
    assert Path(v1["subtitles_path"]).exists()
    assert Path(v1["thumbnail_path"]).exists()
    assert v1["version_number"] == 1
    assert v1["lufs"] == -14.0

    # 3. Edit 9:16 Short version
    short_resp = client.post(
        f"/api/videos/assets/{target['id']}/edit",
        json={
            "editing_style": "shorts_viral",
            "aspect_ratio": "9:16",
            "make_short": True,
            "short_duration_sec": 4.0,
        },
    )
    assert short_resp.status_code == 200
    v2 = short_resp.json()
    assert v2["version_number"] == 2
    assert v2["is_short"] is True
    assert v2["width"] == 1080 and v2["height"] == 1920

    # Verify original file bytes were never modified
    assert Path(target["local_path"]).read_bytes() == orig_bytes
