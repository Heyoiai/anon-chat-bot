import redis

from config import REDIS_URL

redis_client = redis.from_url(REDIS_URL, decode_responses=True)

def add_to_queue(user_id, user_name):
    user_data = f"{user_id}:{user_name}"
    redis_client.lpush('search_queue', user_data)
    print(f"{user_name} добавлен в очередь")

def remove_from_queue(user_id):
    queue = redis_client.lrange('search_queue', 0, -1)
    for user_data in queue:
        if user_data.startswith(f"{user_id}:"):
            redis_client.lrem('search_queue', 0, user_data)
            print(f"❌ {user_id} удален из очереди")
            return True
    return False


def find_partner(exclude_user_id):
    """Найти партнера"""
    queue = redis_client.lrange('search_queue', 0, -1)

    for user_data in queue:
        user_id_str, user_name = user_data.split(':', 1)
        user_id = int(user_id_str)

        if user_id != exclude_user_id:
            return user_id, user_name

    return None, None


def is_in_queue(user_id):
    """Проверяет, в очереди ли пользователь"""
    queue = redis_client.lrange('search_queue', 0, -1)

    for user_data in queue:
        if user_data.startswith(f"{user_id}:"):
            return True

    return False


def clear_queue():
    """Очистить всю очередь"""
    redis_client.delete('search_queue')
    print("🗑️ Очередь очищена")


def get_queue_length():
    """Сколько людей ищет собеседника"""
    return redis_client.llen('search_queue')


        