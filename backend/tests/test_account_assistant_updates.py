from __future__ import annotations


def test_account_register_login_web_desktop_sync_assistant_and_updates(client):
    # 1. Register user from web
    reg = client.post(
        "/api/account/register",
        json={
            "email": "creator@tubepilot.ai",
            "full_name": "Creator Owner",
            "password": "secure-password-123",
            "device_type": "web",
        },
    )
    assert reg.status_code == 200
    token_web = reg.json()["access_token"]
    assert reg.json()["user"]["email"] == "creator@tubepilot.ai"

    # 2. Update sync settings from web
    upd = client.put(
        "/api/account/sync",
        headers={"Authorization": f"Bearer {token_web}"},
        json={
            "theme": "light",
            "selected_languages": ["bn", "en"],
            "channel_settings": {"default_niche": "AI Tutorials"},
            "device_type": "web",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["theme"] == "light"
    assert upd.json()["selected_languages"] == ["bn", "en"]

    # 3. Sign in from desktop PC app & fetch synchronized state
    login_pc = client.post(
        "/api/account/login",
        json={
            "email": "creator@tubepilot.ai",
            "password": "secure-password-123",
            "device_type": "desktop",
        },
    )
    assert login_pc.status_code == 200
    token_pc = login_pc.json()["access_token"]
    assert login_pc.json()["user"]["last_device"] == "desktop"

    sync_pc = client.get("/api/account/sync", headers={"Authorization": f"Bearer {token_pc}"})
    assert sync_pc.status_code == 200
    assert sync_pc.json()["sync_state"]["theme"] == "light"
    assert sync_pc.json()["sync_state"]["selected_languages"] == ["bn", "en"]

    # 4. AI Assistant context-aware chat
    chat = client.post(
        "/api/assistant/chat",
        json={"message": "Recommend a Bengali + English SEO strategy", "languages": ["bn", "en"]},
    )
    assert chat.status_code == 200
    assert chat.json()["suggested_page"] == "seo"
    assert len(chat.json()["reply"]) > 10

    # 5. Live Update Manifest
    upd_check = client.get("/api/updates/latest?current_version=1.0.0")
    assert upd_check.status_code == 200
    assert upd_check.json()["latest_version"] == "1.2.0"
    assert upd_check.json()["update_available"] is True

    # 6. Encrypted In-App Credentials Manager activates Google OAuth without leaking raw secret
    save_cred = client.post(
        "/api/settings/credentials",
        json={
            "google_client_id": "1234567890-abcdef.apps.googleusercontent.com",
            "google_client_secret": "GOCSPX-super-secret-value-999",
        },
    )
    assert save_cred.status_code == 200
    cred_body = save_cred.json()
    assert cred_body["google_client_id_set"] is True
    assert cred_body["google_client_secret_set"] is True
    assert "GOCSPX-super-secret-value-999" not in str(cred_body)

    oauth_start = client.get("/api/auth/google/start")
    assert oauth_start.status_code == 200
    assert oauth_start.json()["configured"] is True
    assert "accounts.google.com/o/oauth2/auth" in oauth_start.json()["authorization_url"]
