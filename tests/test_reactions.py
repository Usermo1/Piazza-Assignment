from datetime import datetime, timedelta, timezone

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

def test_reaction_transitions(client):
    Olga_token = get_token(client, Olga)
    Nick_token = get_token(client, Nick)
    Olga_post = create_post(client, Olga_token, "Olga Tech post", ["Tech"])
    Olga_id = Olga_post["id"]
    assert Olga_post["reactions"] == {"likes": 0, "dislikes": 0}

    response = client.put(f"/posts/{Olga_id}/reaction", json={"value": "like"}, headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert response.json() == {"likes": 1, "dislikes": 0}

    response = client.put(f"/posts/{Olga_id}/reaction", json={"value": "like"}, headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert response.json() == {"likes": 1, "dislikes": 0}

    response = client.put(f"/posts/{Olga_id}/reaction", json={"value": "dislike"}, headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert response.json() == {"likes": 0, "dislikes": 1}

    response = client.put(f"/posts/{Olga_id}/reaction", json={"value": "dislike"}, headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert response.json() == {"likes": 0, "dislikes": 1}

    response = client.put(f"/posts/{Olga_id}/reaction", json={"value": "like"}, headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert response.json() == {"likes": 1, "dislikes": 0}

    response = client.get(f"/posts/{Olga_id}", headers=auth_headers(Nick_token))
    assert response.status_code == 200
    assert response.json()["reactions"] == {"likes": 1, "dislikes": 0}

def test_empty_comment(client):
    Olga_token = get_token(client, Olga)
    Nick_token = get_token(client, Nick)
    Olga_post = create_post(client, Olga_token, "Olga Tech post", ["Tech"])
    Olga_id = Olga_post["id"]

    response = client.post(f"/posts/{Olga_id}/comments", json={"body": ""}, headers=auth_headers(Nick_token))
    assert response.status_code == 422

    response = client.post(f"/posts/{Olga_id}/comments", json={"body": " "}, headers=auth_headers(Nick_token))
    assert response.status_code == 422

    response = client.get(f"/posts/{Olga_id}", headers=auth_headers(Nick_token))
    assert response.status_code == 200
    data = response.json()
    assert len(data["comments"]) == 0
