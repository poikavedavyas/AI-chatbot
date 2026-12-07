from uuid import uuid4

def test_register(client):
    email = f"test_{uuid4().hex}@example.com"

    response = client.post(
        "/register",
        json={
            "email": email,
            "password": "TestPassword@123"
        }
    )

    assert response.status_code == 200

def test_duplicate_register(client):
    email = f"duplicate_{uuid4().hex}@example.com"

    # First registration
    first_response = client.post(
        "/register",
        json={
            "email": email,
            "password": "TestPassword@123"
        }
    )

    assert first_response.status_code == 200

    # Second registration with same email
    second_response = client.post(
        "/register",
        json={
            "email": email,
            "password": "TestPassword@123"
        }
    )

    assert second_response.status_code == 400

def test_login(client):
    email = f"login_{uuid4().hex}@example.com"

    # Register a new user
    register_response = client.post(
        "/register",
        json={
            "email": email,
            "password": "TestPassword@123"
        }
    )

    assert register_response.status_code == 200

    # Login using the same credentials
    response = client.post(
        "/login",
        json={
            "email": email,
            "password": "TestPassword@123"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "access_token" in data
    assert data["token_type"] == "bearer"

def test_login_wrong_password(client):
    # First, register a user
    client.post(
        "/register",
        json={
            "email": "wrongpass@example.com",
            "password": "TestPassword@123"
        }
    )

    # Attempt login with incorrect password
    response = client.post(
        "/login",
        json={
            "email": "wrongpass@example.com",
            "password": "WrongPassword@123"
        }
    )

    assert response.status_code == 401
