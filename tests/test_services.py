from datetime import datetime, timedelta, timezone
from routers import posts
from services.reactions import apply_reaction
from services.ranking import get_most_active_post
import models

def test_is_post_expired(monkeypatch):
    expires_at = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
    post_object = models.Post(expires_at=expires_at)

    simulated_time = expires_at - timedelta(seconds=1)
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return simulated_time
    monkeypatch.setattr(posts, "datetime", FixedDateTime)
    assert posts.is_post_expired(post_object) is False

    simulated_time = expires_at 
    assert posts.is_post_expired(post_object) is True

    simulated_time = expires_at + timedelta(seconds=1)
    assert posts.is_post_expired(post_object) is True

#changing reactions tests
def test_apply_reaction(db_session):
    Olga_user = models.User(username="Olga", email="olga@example.com", hashed_password="string123")
    Nick_user = models.User(username="Nick", email="nick@example.com", hashed_password="string123")
    db_session.add_all([Olga_user, Nick_user])
    db_session.flush()
    created_at = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
    expires_at = created_at + timedelta(days=1)
    post_object = models.Post(author_id = Olga_user.id, title	= "Olga Tech post", body = "Testing reactions", created_at = created_at, expires_at=expires_at)
    db_session.add(post_object)
    db_session.flush() 
    result = apply_reaction(db = db_session, post_id = post_object.id, user_id = Nick_user.id, reaction = "like")
    assert result == {"likes": 1, "dislikes": 0}
    result = apply_reaction(db = db_session, post_id = post_object.id, user_id = Nick_user.id, reaction = "like")
    assert result == {"likes": 1, "dislikes": 0}
    result = apply_reaction(db = db_session, post_id = post_object.id, user_id = Nick_user.id, reaction = "dislike")
    assert result == {"likes": 0, "dislikes": 1}
    result = apply_reaction(db = db_session, post_id = post_object.id, user_id = Nick_user.id, reaction = "dislike")
    assert result == {"likes": 0, "dislikes": 1}
    result = apply_reaction(db = db_session, post_id = post_object.id, user_id = Nick_user.id, reaction = "like")
    assert result == {"likes": 1, "dislikes": 0}

#most active post unit test
def test_get_most_active_post(db_session):
    Olga_user = models.User(username="Olga", email="olga@example.com", hashed_password="string123")
    Nick_user = models.User(username="Nick", email="nick@example.com", hashed_password="string123")
    db_session.add_all([Olga_user, Nick_user])
    db_session.flush()
    olga_created_at = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
    olga_expires_at = olga_created_at + timedelta(days=1)
    olga_post_object = models.Post(author_id = Olga_user.id, title = "Olga Tech post", body = "Testing most active post", created_at = olga_created_at, expires_at= olga_expires_at)
    nick_created_at = datetime(2026, 12, 10, 12, 1, 0, tzinfo=timezone.utc)
    nick_expires_at = nick_created_at + timedelta(days=1)
    nick_post_object = models.Post(author_id = Nick_user.id, title = "Nick Tech post", body = "Testing most active post", created_at = nick_created_at, expires_at= nick_expires_at)
    db_session.add_all([olga_post_object, nick_post_object])
    topic_object = models.Topic(name="Tech")
    db_session.add(topic_object)
    db_session.flush() 
    db_session.execute(models.posts_topics.insert().values(post_id=olga_post_object.id, topic_id=topic_object.id))
    db_session.execute(models.posts_topics.insert().values(post_id=nick_post_object.id, topic_id=topic_object.id))
    simulated_time = datetime(2026, 12, 10, 12, 2, 0, tzinfo=timezone.utc)
    
    #Zero reactions — newest post wins
    ranking_result = get_most_active_post(db = db_session, topic = "Tech", now = simulated_time)
    assert ranking_result.id == nick_post_object.id

    #Higher activity score wins
    reaction_result = apply_reaction(db = db_session, post_id = olga_post_object.id, user_id = Nick_user.id, reaction = "like")
    ranking_result = get_most_active_post(db = db_session, topic = "Tech", now = simulated_time)
    assert reaction_result == {"likes": 1, "dislikes": 0}
    assert ranking_result.id == olga_post_object.id

    #Equal activity — newest post wins    
    reaction_result = apply_reaction(db = db_session, post_id = nick_post_object.id, user_id = Olga_user.id, reaction = "dislike")
    ranking_result = get_most_active_post(db = db_session, topic = "Tech", now = simulated_time)
    assert reaction_result == {"likes": 0, "dislikes": 1}
    assert ranking_result.id == nick_post_object.id

    #Equal activity and timestamp — lowest ID wins
    nick_post_object.created_at = olga_post_object.created_at
    db_session.flush()
    assert nick_post_object.created_at == olga_post_object.created_at
    assert olga_post_object.id < nick_post_object.id
    ranking_result = get_most_active_post(db = db_session, topic = "Tech", now = simulated_time)
    assert ranking_result.id == olga_post_object.id

    #Expired posts are excluded
    simulated_time = olga_expires_at
    ranking_result = get_most_active_post(db = db_session, topic = "Tech", now = simulated_time)
    assert ranking_result.id == nick_post_object.id

    #No live posts — returns None
    simulated_time = nick_expires_at
    ranking_result = get_most_active_post(db = db_session, topic = "Tech", now = simulated_time)
    assert ranking_result is None