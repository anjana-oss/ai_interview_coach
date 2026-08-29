from fastapi.testclient import TestClient
from routers.auth import app

client = TestClient(app)
import pytest


@pytest.fixture(autouse=True)
def create_test_users():
    client.post(
        "/signup",
        json={
            "username": "ci_test_user",
            "email": "anjjj@gmail.com",
            "password": "anjjj",
        },
    )

def get_auth_headers():
    response = client.post(
        "/login",
        json={"email": "anjjj@gmail.com", "password": "anjjj"},
    )

    token = response.json()["token"]

    return {"Authorization": f"Bearer {token}"}


def test_login_missing_fields():
    response = client.post("/login", json={})

    assert response.status_code == 422


def test_login_success():
    response = client.post(
        "/login",
        json={"email": "anjjj@gmail.com", "password": "anjjj"},
    )

    assert response.status_code == 200
    assert "token" in response.json()

def test_login_wrong_password():
    response = client.post(
        "/login", json={"email": "anjjj@gmail.com", "password": "wrongpassword"}
    )

    assert response.status_code == 401


def test_login_user_not_found():
    response = client.post(
        "/login",
        json={
            "email": "definitely_not_a_real_user_123@gmail.com",
            "password": "anything",
        },
    )

    assert response.status_code == 404


def test_login_wrong_email_format():
    response = client.post(
        "/login", json={"email": "not-an-email", "password": "anything"}
    )

    assert response.status_code == 404


def test_signup_success():
    response = client.post(
        "/signup",
        json={
            "username": "test_user_999",
            "email": "test_user_999@gmail.com",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200


def test_signup_missing_fields():
    response = client.post("/signup", json={})

    assert response.status_code == 422


def test_start_interview_missing_fields():
    response = client.post("/start-interview", json={},headers=get_auth_headers())

    assert response.status_code == 422


def test_start_interview_invalid_resume():
    response = client.post(
        "/start-interview",
        json={
            "resume_id": 999999,
            "role": "sde",
            "experience_level": "0 years",
            "difficulty": "easy",
            "personality": "friendly",
        },
        headers=get_auth_headers(),
    )

    assert response.status_code == 404


def test_start_interview_wrong_resume_type():
    response = client.post(
        "/start-interview",
        json={
            "resume_id": "wrong",
            "role": "sde",
            "experience_level": "0 years",
            "difficulty": "easy",
            "personality": "friendly",
        },
        headers=get_auth_headers(),
    )

    assert response.status_code == 422


def test_start_interview_without_token():
    response = client.post(
        "/start-interview",
        json={
            "resume_id": 1,
            "role": "sde",
            "experience_level": "0 years",
            "difficulty": "easy",
            "personality": "friendly",
        },
    )

    assert response.status_code in [401, 403]


def test_submit_answer_missing_fields():
    response = client.post("/submit-answer", json={},headers=get_auth_headers())

    assert response.status_code == 422


def test_submit_answer_invalid_question():
    response = client.post(
        "/submit-answer",
        json={"question_id": 999999, "answer_text": "test answer"},
        headers=get_auth_headers(),
    )

    assert response.status_code == 404


def test_submit_answer_without_token():
    response = client.post(
        "/submit-answer", json={"question_id": 1, "answer_text": "test answer"}
    )

    assert response.status_code in [401, 403]


def test_end_interview_missing_session_id():
    response = client.post("/end-interview", json={},headers=get_auth_headers())

    assert response.status_code == 422


def test_end_interview_invalid_session():
    response = client.post(
        "/end-interview?session_id=999999", headers=get_auth_headers()
    )

    assert response.status_code == 404


def test_end_interview_without_token():
    response = client.post("/end-interview?session_id=1")

    assert response.status_code in [401, 403]


def test_interview_summary_invalid_session():
    response = client.get("/interview-summary/999999", headers=get_auth_headers())

    assert response.status_code == 404


def test_summary_without_token():
    response = client.get("/interview-summary/1")

    assert response.status_code in [401, 403]


def test_upload_resume_missing_file():
    response = client.post("/upload_resume",headers=get_auth_headers())

    assert response.status_code == 422
