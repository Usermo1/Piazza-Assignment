from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import models
from application import create_app
from database import get_db

Olga = {"email": "olga@example.com", "password": "secret123"}
Nick = {"email": "nick@example.com", "password": "secret123"}


def future_expiry(minutes=1440):
    return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat()

def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}

def get_token(client, user):
    registered = client.post("/auth/register", json=user)
    assert registered.status_code == 201
    login = client.post("/auth/login", json={"email": user["email"],"password": user["password"]})
    assert login.status_code == 200
    return login.json()["access_token"]

def create_post(client, token, title, topics, minutes=1440):
    response = client.post("/posts/",json={"title": title, "body": "Testing Piazza reactions", "expires_at": future_expiry(minutes), "topics": topics},headers=auth_headers(token))
    assert response.status_code == 201
    return response.json()

def test_database_persistence(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'piazza-test.db'}",
        connect_args={"check_same_thread": False},
    )
    sessions = sessionmaker(bind=engine)
    app = create_app(engine)

    with sessions() as session:
        session.add_all([
            models.Topic(name="Politics"),
            models.Topic(name="Health"), 
            models.Topic(name="Sport"),
            models.Topic(name="Tech")
        ])
        session.commit()

    def override_db():
        with sessions() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:      
        Olga_token = get_token(client, Olga)
        Nick_token = get_token(client, Nick)
        Olga_post = create_post(client, Olga_token, "Olga Tech and Health post", ["Tech", "Health"])
        Olga_id = Olga_post["id"]
        response = client.put(f"/posts/{Olga_id}/reaction", json={"value": "like"}, headers=auth_headers(Nick_token))
        assert response.status_code == 200
        assert response.json() == {"likes": 1, "dislikes": 0}
        response = client.post(f"/posts/{Olga_id}/comments", json={"body": "Testing persistence"}, headers=auth_headers(Nick_token))
        assert response.status_code == 201
        response = client.get(f"/posts/{Olga_id}", headers=auth_headers(Nick_token))
        assert response.status_code == 200
        post_before_restart = response.json()
        assert post_before_restart["id"] == Olga_id
        assert post_before_restart["title"] == "Olga Tech and Health post"
        assert post_before_restart["reactions"] == {"likes": 1, "dislikes": 0}
        assert len(post_before_restart["comments"]) == 1
        assert post_before_restart["comments"][0]["body"] == "Testing persistence"
    
    app.dependency_overrides.clear()
    engine.dispose()

    new_engine = create_engine(
        f"sqlite:///{tmp_path / 'piazza-test.db'}",
        connect_args={"check_same_thread": False},
    )
    new_sessions = sessionmaker(bind=new_engine)
    new_app = create_app(new_engine)

    def new_override_db():
        with new_sessions() as session:
            yield session
        
    new_app.dependency_overrides[get_db] = new_override_db
    with TestClient(new_app) as client:
        login = client.post("/auth/login", json={"email": Olga["email"], "password": Olga["password"]})
        assert login.status_code == 200
        Olga_token = login.json()["access_token"]
        login = client.post("/auth/login", json={"email": Nick["email"], "password": Nick["password"]})
        assert login.status_code == 200
        Nick_token = login.json()["access_token"]
        response = client.get(f"/posts/{Olga_id}", headers=auth_headers(Nick_token))
        assert response.status_code == 200
        post_after_restart = response.json()
        assert post_after_restart == post_before_restart
    
    new_app.dependency_overrides.clear()
    new_engine.dispose()