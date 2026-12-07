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
    # First registration
    client.post(
        "/register",
        json={
            "email": "duplicate@example.com",
            "password": "TestPassword@123"
        }
    )

    # Second registration with same email
    response = client.post(
        "/register",
        json={
            "email": "duplicate@example.com",
            "password": "TestPassword@123"
        }
    )

    assert response.status_code == 400


def test_login(client):
    # First, register a user
    client.post(
        "/register",
        json={
            "email": "loginuser@example.com",
            "password": "TestPassword@123"
        }
    )

    

    # Now login using the same credentials
    response = client.post(
        "/login",
        json={
            "email": "loginuser@example.com",
            "password": "TestPassword@123"
        }
    )

    print("Login status:", response.status_code)
    print("Login response:", response.text)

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
