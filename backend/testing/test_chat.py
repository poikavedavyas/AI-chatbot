
import pytest
from main import main

from uuid import uuid4
from types import SimpleNamespace


# Create one authenticated user for the chat tests
@pytest.fixture(scope="module")
def auth_headers(client):

    email = f"chat_{uuid4().hex}@example.com"
    password = "TestPassword@123"

    # Register user
    client.post(
        "/register",
        json={
            "email": email,
            "password": password
        }
    )

    # Login
    response = client.post(
        "/login",
        json={
            "email": email,
            "password": password
        }
    )

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


# Helper to replace the real Groq API call
def mock_groq(monkeypatch, reply="Hello from test AI!"):

    def fake_create(*args, **kwargs):

        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=reply)
                )
            ]
        )

    monkeypatch.setattr(
        main.client.chat.completions,
        "create",
        fake_create
    )


# TEST 1: Successful chat request
def test_chat_success(client, auth_headers, monkeypatch):

    mock_groq(monkeypatch)

    response = client.post(
        "/chat",
        json={
            "messages": [
                {
                    "role": "user",
                    "content": "Hello!"
                }
            ],
            "conversation_id": None
        },
        headers=auth_headers
    )

    print("Status:", response.status_code)
    print("Response:", response.text)

    assert response.status_code == 200

    data = response.json()

    assert "conversation_id" in data
    assert data["conversation_id"] is not None

    assert data["bot_reply"] == "Hello from test AI!"

    # Verify that the conversation can be retrieved
    conversation_id = data["conversation_id"]

    conversation_response = client.get(
        f"/conversations/{conversation_id}",
        headers=auth_headers
    )

    assert conversation_response.status_code == 200


# TEST 2: Empty messages
def test_chat_empty_messages(client, auth_headers):

    response = client.post(
        "/chat",
        json={
            "messages": [],
            "conversation_id": None
        },
        headers=auth_headers
    )

    assert response.status_code == 400


# TEST 3: Invalid conversation ID
def test_chat_invalid_conversation(client, auth_headers, monkeypatch):

    mock_groq(monkeypatch)

    response = client.post(
        "/chat",
        json={
            "messages": [
                {
                    "role": "user",
                    "content": "Hello!"
                }
            ],
            "conversation_id": -1
        },
        headers=auth_headers
    )

    assert response.status_code == 404


# TEST 4: Groq API failure
def test_chat_groq_failure(client, auth_headers, monkeypatch):

    def fake_create(*args, **kwargs):
        raise Exception("Simulated Groq API failure")

    monkeypatch.setattr(
        main.client.chat.completions,
        "create",
        fake_create
    )

    response = client.post(
        "/chat",
        json={
            "messages": [
                {
                    "role": "user",
                    "content": "Hello!"
                }
            ],
            "conversation_id": None
        },
        headers=auth_headers
    )

    assert response.status_code == 502
