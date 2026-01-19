import redis
from config import REDIS_URL

redis_client = redis.from_url(REDIS_URL, decode_responses=True)

def create_chat(user1_id, user2_id):
    """Создать чат между двумя пользователями"""
    redis_client.set(f"chat:{user1_id}", user2_id)
    redis_client.set(f"chat:{user2_id}", user1_id)
    print(f"💬 Создан чат: {user1_id} <-> {user2_id}")

def get_partner(user_id):
    """Получить ID собеседника"""
    partner_id = redis_client.get(f"chat:{user_id}")
    return int(partner_id) if partner_id else None


def end_chat(user_id):
    """Завершить чат"""
    partner_id = get_partner(user_id)

    if partner_id:
        redis_client.delete(f"chat:{user_id}")
        redis_client.delete(f"chat:{partner_id}")
        print(f"🚪 Чат завершен: {user_id} и {partner_id}")

    return partner_id


def is_in_chat(user_id):
    """Проверяет, в чате ли пользователь"""
    return redis_client.exists(f"chat:{user_id}") == 1
