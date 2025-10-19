# tests/test_auth.py
def test_register_login_refresh(client):
    email = "user@example.com"
    password = "Passw0rd!"

    # register
    r = client.post("/auth/register", json={"email": email, "password": password})
    assert r.status_code in (200, 201)
    # login
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    tokens = r.get_json()
    assert "access_token" in tokens

    # refresh (si tu exposes /auth/refresh avec refresh_token dans Authorization)
    if "refresh_token" in tokens:
        r = client.post("/auth/refresh", headers={"Authorization": f"Bearer {tokens['refresh_token']}"})
        assert r.status_code == 200
        refreshed = r.get_json()
        assert "access_token" in refreshed
