def test_profile_without_token(client):

    response = client.get("/profile")

    assert response.status_code == 401

def test_profile_with_invalid_token(client):

    headers = {
        "Authorization": "Bearer fake_token_123"
    }

    response = client.get("/profile", headers=headers)

    assert response.status_code == 401

from uuid import uuid4


def test_profile_with_valid_token(client):

    email = f"profile_{uuid4().hex}@example.com"
    password = "TestPassword@123"

    # Register a user
    client.post(
        "/register",
        json={
            "email": email,
            "password": password
        }
    )

    # Login and obtain JWT token
    login_response = client.post(
        "/login",
        json={
            "email": email,
            "password": password
        }
    )

    token = login_response.json()["access_token"]

    # Access protected endpoint using token
    headers = {
        "Authorization": f"Bearer {token}"
    }

    response = client.get("/profile", headers=headers)

    assert response.status_code == 200