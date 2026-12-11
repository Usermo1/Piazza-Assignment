from datetime import datetime, timedelta, timezone
from routers import posts, topics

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

def test_multiple_topics(client):
    Olga_token = get_token(client, Olga)
    Nick_token = get_token(client, Nick)
    Olga_post = create_post(client, Olga_token, "Olga Tech and Health post", ["Tech", "Health"])
    Olga_id = Olga_post["id"]

    #Test post is in the Tech posts
    response = client.get("/posts/", params={"topic": "Tech"}, headers=auth_headers(Nick_token))
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == Olga_id

    #Test post is in the Health posts
    response = client.get("/posts/", params={"topic": "Health"}, headers=auth_headers(Nick_token))
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == Olga_id

    #Test post is not in the Sport posts
    response = client.get("/posts/", params={"topic": "Sport"}, headers=auth_headers(Nick_token))
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 0

def test_empty_ranking(client):
    Olga_token = get_token(client, Olga)
    Nick_token = get_token(client, Nick)
    response = client.get("/topics/Tech/most-active", headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert len(response.json()) == 0

def test_comments_not_counted(client):
    Olga_token = get_token(client, Olga)
    Nick_token = get_token(client, Nick)
    Olga_post = create_post(client, Olga_token, "Olga Tech post", ["Tech"])
    Olga_id = Olga_post["id"]
    Nick_post = create_post(client, Nick_token, "Nick Tech post", ["Tech"])
    Nick_id = Nick_post["id"]

    response = client.put(f"/posts/{Olga_id}/reaction", json={"value": "like"}, headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert response.json() == {"likes": 1, "dislikes": 0}

    for number in range(1, 4):
        response = client.post(f"/posts/{Nick_id}/comments", json={"body": f"Comment {number}"}, headers=auth_headers(Olga_token))
        assert response.status_code == 201
    
    response = client.get("/topics/Tech/most-active", headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == Olga_id

#expired post unit test
def test_expired_posts_excluded(client, monkeypatch):
    Olga_token = get_token(client, Olga)
    Nick_token = get_token(client, Nick)
    Olga_post = create_post(client, Olga_token, "Olga Tech post", ["Tech"], minutes=5)
    Olga_id = Olga_post["id"]
    Nick_post = create_post(client, Nick_token, "Nick Tech post", ["Tech"])
    Nick_id = Nick_post["id"]

    response = client.put(f"/posts/{Olga_id}/reaction", json={"value": "like"}, headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert response.json() == {"likes": 1, "dislikes": 0}
    response = client.get("/topics/Tech/most-active", headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == Olga_id

    simulated_time = datetime.now(timezone.utc) + timedelta(minutes=6)
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return simulated_time

    monkeypatch.setattr(posts, "datetime", FixedDateTime)
    monkeypatch.setattr(topics, "datetime", FixedDateTime)
    
    response = client.get("/topics/Tech/most-active", headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == Nick_id

#tiebreaker unit test
def test_ranking_tiebreakers(client, monkeypatch):
    Olga_token = get_token(client, Olga)
    Nick_token = get_token(client, Nick)
    Olga_post = create_post(client, Olga_token, "Olga Tech post", ["Tech"])
    Olga_id = Olga_post["id"]
    Nick_post = create_post(client, Nick_token, "Nick Tech post", ["Tech"])
    Nick_id = Nick_post["id"]

    response = client.get("/topics/Tech/most-active", headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert Olga_post["created_at"] < Nick_post["created_at"]
    assert response.json()[0]["id"] == Nick_id

    simulated_time = datetime.now(timezone.utc)
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return simulated_time

    monkeypatch.setattr(posts, "datetime", FixedDateTime)
    monkeypatch.setattr(topics, "datetime", FixedDateTime)

    Olga_post = create_post(client, Olga_token, "Olga Health post", ["Health"])
    Olga_id = Olga_post["id"]
    Nick_post = create_post(client, Nick_token, "Nick Health post", ["Health"])
    Nick_id = Nick_post["id"]
    assert Olga_post["created_at"] == Nick_post["created_at"]
    assert Olga_id < Nick_id
    response = client.get("/topics/Health/most-active", headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == Olga_id

