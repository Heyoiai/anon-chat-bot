# main.py
"""
Главный файл для запуска бота на aiogram 3.x
"""

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode

from config import BOT_TOKEN
from bot.handlers import router
import redis_db.queue as queue_db
from aiogram.client.default import DefaultBotProperties
# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Глобальная переменная для бота (нужна для отправки сообщений из других модулей)
bot = None


async def on_startup():
    """Действия при запуске бота"""
    logger.info("🤖 Бот запускается...")

    # Очищаем старую очередь (на всякий случай)
    queue_db.clear_queue()

    # Можно отправить сообщение админу
    # if ADMIN_ID:
    #     await bot.send_message(ADMIN_ID, "✅ Бот запущен!")

    logger.info("✅ Бот готов к работе!")


async def on_shutdown():
    """Действия при остановке бота"""
    logger.info("🛑 Бот останавливается...")

    # Очищаем очередь при остановке
    queue_db.clear_queue()

    logger.info("✅ Бот остановлен.")


async def main():
    """Основная функция запуска"""
    global bot

    # Проверяем токен
    if not BOT_TOKEN:
        logger.error("❌ BOT_TOKEN не найден. Проверьте файл .env")
        return

    # Создаем объекты бота и диспетчера
    bot = Bot(token=BOT_TOKEN,
              default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    # Регистрируем роутер
    dp.include_router(router)

    # Регистрируем обработчики событий
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    try:
        # Запускаем бота
        logger.info("⏳ Запускаем бота...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.error(f"❌ Ошибка при работе бота: {e}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    # Запускаем асинхронную функцию
    asyncio.run(main())