from datetime import datetime, timedelta, timezone
from routers import posts, topics

Olga = {"email": "olga@example.com", "password": "secret123"}
Nick = {"email": "nick@example.com", "password": "secret123"}
Mary = {"email": "mary@example.com", "password": "secret123"}
Nesta = {"email": "nesta@example.com", "password": "secret123"}

def future_expiry(minutes=1440):
    return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat()

def get_token(client, user):
    #TC01 Olga, Nick, Mary and Nestor register successfully
    registered = client.post("/auth/register", json=user)
    assert registered.status_code == 201
    login = client.post("/auth/login", json={"email": user["email"],"password": user["password"]})
    assert login.status_code == 200
    return login.json()["access_token"]

def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}

def create_post(client, token, title, topics, minutes=1440):
    response = client.post("/posts/",json={"title": title, "body": "Testing Piazza interactions", "expires_at": future_expiry(minutes), "topics": topics},headers=auth_headers(token))
    assert response.status_code == 201
    return response.json()

def test_piazza_interactions(client, monkeypatch):
    #TC02 All four users log in and receive tokens
    Olga_token = get_token(client, Olga)
    Nick_token = get_token(client, Nick)
    Mary_token = get_token(client, Mary)
    Nesta_token = get_token(client, Nesta)

    #TC03 Olga’s request without a token is rejected
    response = client.get("/posts/")
    assert response.status_code == 401

    #TC04	Olga creates a Tech post with an expiry timestamp
    Olga_post = create_post(client, Olga_token, "Olga Tech post", ["Tech"])

    #TC05 Nick creates another Tech post
    Nick_post = create_post(client, Nick_token, "Nick Tech post", ["Tech"])

    #TC06 Mary creates another Tech post
    Mary_post = create_post(client, Mary_token, "Mary Tech post", ["Tech"])

    Olga_id = Olga_post["id"]
    Nick_id = Nick_post["id"]
    Mary_id = Mary_post["id"]

    #TC07 Tech browsing returns three posts with no initial reactions or comments
    response = client.get("/posts/", params={"topic": "Tech"}, headers=auth_headers(Olga_token))
    assert response.status_code == 200
    assert len(response.json()) == 3
    for post in response.json():
        assert post["reactions"]["likes"] == 0
        assert post["reactions"]["dislikes"] == 0
        assert post["comments"] == []
        assert post["status"] == "Live"

    #TC08 Nick and Olga like Mary’s post
    for token in [Olga_token, Nick_token]:
        response = client.put(f"/posts/{Mary_id}/reaction", json={"value": "like"}, headers=auth_headers(token))
        assert response.status_code == 200

    #TC09 Nestor likes Nick’s post and dislikes Mary’s post
    response = client.put(f"/posts/{Nick_id}/reaction", json={"value": "like"}, headers=auth_headers(Nesta_token))
    assert response.status_code == 200
    assert response.json() == {"likes": 1, "dislikes": 0}
    response = client.put(f"/posts/{Mary_id}/reaction", json={"value": "dislike"}, headers=auth_headers(Nesta_token))
    assert response.status_code == 200
    assert response.json() == {"likes": 2, "dislikes": 1}

    #TC10 Counts show Mary with two likes and one dislike, and Nick with one like
    response = client.get(f"/posts/{Olga_id}", headers=auth_headers(Olga_token))
    assert response.status_code == 200
    assert response.json()["reactions"] == {"likes": 0, "dislikes": 0}
    response = client.get(f"/posts/{Nick_id}", headers=auth_headers(Olga_token))
    assert response.status_code == 200
    assert response.json()["reactions"] == {"likes": 1, "dislikes": 0}
    response = client.get(f"/posts/{Mary_id}", headers=auth_headers(Olga_token))
    assert response.status_code == 200
    assert response.json()["reactions"] == {"likes": 2, "dislikes": 1}

    #TC11 Mary’s attempt to like her own post is rejected
    response = client.put(f"/posts/{Mary_id}/reaction", json={"value": "like"}, headers=auth_headers(Mary_token))
    assert response.status_code == 403

    #TC12 Nick and Olga each add at least two comments to Mary’s post
    for token in [Olga_token, Nick_token]:
        for number in range(1, 3):
            response = client.post(f"/posts/{Mary_id}/comments", json={"body": f"Comment {number}"}, headers=auth_headers(token))
            assert response.status_code == 201

    #TC13 Browsing returns the correct reaction counts and comments
    response = client.get(f"/posts/{Mary_id}", headers=auth_headers(Mary_token))
    assert response.status_code == 200
    data = response.json()
    assert data["reactions"]["likes"] == 2
    assert data["reactions"]["dislikes"] == 1
    assert len(data["comments"]) == 4

    #TC14 Nestor creates a Health post
    health_post = create_post(client, Nesta_token, "Nesta Health post", ["Health"], minutes=5)
    health_id = health_post["id"]

    #TC15 Health browsing returns the appropriate Health post
    response = client.get("/posts/", params={"topic": "Health"}, headers=auth_headers(Mary_token))

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == health_id

    # TC16 Mary comments on Nestor’s live Health post
    response = client.post(f"/posts/{health_id}/comments", json={"body": "Comment test"}, headers=auth_headers(Mary_token))
    assert response.status_code == 201

    #Introduced to bring forward the application clock to test for expiry without the need to wait
    simulated_time = datetime.now(timezone.utc) + timedelta(minutes=6)

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return simulated_time

    monkeypatch.setattr(posts, "datetime", FixedDateTime)
    monkeypatch.setattr(topics, "datetime", FixedDateTime)


    # TC17 Mary’s attempted reaction after its expiry is rejected
    response = client.put(f"/posts/{health_id}/reaction", json={"value": "like"}, headers=auth_headers(Mary_token))
    assert response.status_code == 409

    #TC18 The expired Health post remains readable with its existing comment
    response = client.get(f"/posts/{health_id}", headers=auth_headers(Mary_token))
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == health_id
    assert data["status"] == "Expired"
    assert data["reactions"]["likes"] == 0
    assert data["reactions"]["dislikes"] == 0
    assert len(data["comments"]) == 1
    assert data["comments"][0]["body"] == "Comment test"

    #TC19 Expired-post browsing for Sport returns an empty list when none exist
    response = client.get("/posts/", params={"topic": "Sport", "status": "Expired"}, headers=auth_headers(Mary_token))
    assert response.json() == []
    assert response.status_code == 200
  
    #TC20 Mary’s post is the most-active Tech post while the relevant Tech posts remain live
    response = client.get("/topics/Tech/most-active", headers=auth_headers(Mary_token))
    assert response.status_code == 200
    assert len(response.json()) == 1
    data = response.json()[0]
    assert data["id"] == Mary_id
    assert data["reactions"]["likes"] == 2
    assert data["reactions"]["dislikes"] == 1
    assert data["status"] == "Live"