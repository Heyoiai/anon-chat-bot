# bot/handlers.py
"""
Все обработчики для aiogram 3.x
"""

import asyncio
import logging
from datetime import datetime

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart

import redis_db.queue as queue
import redis_db.chats as chats
import bot.keyboards as kb
from config import ADMIN_ID

# Создаем роутер
router = Router()

# Тексты сообщений
TEXTS = {
    'start': """
👋 Привет! Это анонимный чат-бот!

Здесь можно поговорить с незнакомцем анонимно.

🎯 **Как работает:**
1. Нажми «Найти собеседника»
2. Бот найдет случайного человека
3. Общайтесь без имен и фото
4. Выйти можно в любой момент

⚡ **Особенности:**
• Сообщения отправляются мгновенно
• Полная анонимность
• Автоматический поиск

Нажми кнопку ниже чтобы начать! 👇
""",

    'search_start': "🔍 Ищем собеседника...",
    'search_waiting': "⏳ Ожидаем, пока кто-нибудь присоединится...",
    'search_cancel': "❌ Поиск отменен.",
    'search_not_found': "😔 Никого не нашли. Попробуйте позже!",
    'search_found': "✅ Собеседник найден! Можете общаться анонимно.",

    'chat_connected': "💬 Вы подключены к чату! Пишите сообщения ниже.",
    'chat_leave': "🚪 Вы вышли из чата.",
    'chat_partner_left': "🚪 Собеседник вышел из чата.",

    'error_in_chat': "❌ Вы уже в чате! Сначала выйдите из текущего.",
    'error_not_in_chat': "❌ Вы не в чате. Начните поиск собеседника.",
    'error_in_search': "❌ Вы уже ищете собеседника!",
    'error_not_in_search': "❌ Вы не ищете собеседника.",

    'help': """
ℹ️ **Помощь по боту**

**Команды:**
/start - Начать работу с ботом
/stop - Выйти из чата или отменить поиск
/help - Показать эту справку

**Как пользоваться:**
1. Нажмите «Найти собеседника»
2. Дождитесь, пока бот найдет кого-то
3. Пишите сообщения - они будут отправлены собеседнику
4. Чтобы выйти, нажмите «Выйти из чата»

**Важно:**
• Не сообщайте личные данные
• Уважайте собеседника
• Для выхода можно использовать /stop
"""
}


# ========== КОМАНДЫ ==========

@router.message(CommandStart())
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    user = message.from_user
    logging.info(f"Пользователь {user.id} запустил бота")

    # Очищаем старые состояния
    if chats.is_in_chat(user.id):
        partner_id = chats.end_chat(user.id)

    if queue.is_in_queue(user.id):
        queue.remove_from_queue(user.id)

    # Отправляем приветствие
    await message.answer(
        TEXTS['start'],
        reply_markup=kb.get_main_menu()
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Обработчик команды /help"""
    await message.answer(
        TEXTS['help'],
        reply_markup=kb.get_help_menu()
    )


@router.message(Command("stop"))
async def cmd_stop(message: Message):
    """Обработчик команды /stop"""
    user = message.from_user

    if chats.is_in_chat(user.id):
        # Выходим из чата
        partner_id = chats.end_chat(user.id)

        await message.answer(
            TEXTS['chat_leave'],
            reply_markup=kb.get_main_menu()
        )

        # Уведомляем собеседника
        if partner_id:
            try:
                await message.bot.send_message(
                    chat_id=partner_id,
                    text=TEXTS['chat_partner_left'],
                    reply_markup=kb.get_main_menu()
                )
            except Exception as e:
                logging.error(f"Не удалось уведомить {partner_id}: {e}")

    elif queue.is_in_queue(user.id):
        # Отменяем поиск
        queue.remove_from_queue(user.id)
        await message.answer(
            TEXTS['search_cancel'],
            reply_markup=kb.get_main_menu()
        )

    else:
        await message.answer(
            "Вы ничего не делаете. Начните поиск собеседника!",
            reply_markup=kb.get_main_menu()
        )


# ========== КНОПКИ ==========

@router.callback_query(F.data == "search")
async def handle_search(callback: CallbackQuery):
    """Обработка кнопки 'Найти собеседника'"""
    user = callback.from_user

    # Проверяем, не в чате ли уже
    if chats.is_in_chat(user.id):
        await callback.answer(TEXTS['error_in_chat'], show_alert=True)
        return

    # Проверяем, не ищет ли уже
    if queue.is_in_queue(user.id):
        await callback.answer(TEXTS['error_in_search'], show_alert=True)
        return

    # Добавляем в очередь
    user_name = user.username or user.first_name or "Аноним"
    queue.add_to_queue(user.id, user_name)

    await callback.message.edit_text(
        TEXTS['search_start'],
        reply_markup=kb.get_search_menu()
    )

    # Сразу ищем партнера
    partner_id, partner_name = queue.find_partner(user.id)

    if partner_id:
        # Нашли партнера! Создаем чат
        chats.create_chat(user.id, partner_id)
        queue.remove_from_queue(user.id)
        queue.remove_from_queue(partner_id)

        # Обновляем сообщение пользователю
        await callback.message.edit_text(
            TEXTS['search_found'],
            reply_markup=kb.get_chat_menu()
        )

        # Уведомляем партнера
        try:
            await callback.bot.send_message(
                chat_id=partner_id,
                text=TEXTS['search_found'],
                reply_markup=kb.get_chat_menu()
            )
        except Exception as e:
            logging.error(f"Не удалось уведомить {partner_id}: {e}")
    else:
        # Не нашли сразу, ждем 30 секунд
        await callback.message.edit_text(
            TEXTS['search_waiting'],
            reply_markup=kb.get_search_menu()
        )

        # Ждем 30 секунд, проверяя каждую секунду
        for i in range(30):
            await asyncio.sleep(1)

            # Проверяем, не отменил ли пользователь поиск
            if not queue.is_in_queue(user.id):
                return

            # Пробуем найти партнера
            partner_id, partner_name = queue.find_partner(user.id)

            if partner_id:
                # Нашли! Создаем чат
                chats.create_chat(user.id, partner_id)
                queue.remove_from_queue(user.id)
                queue.remove_from_queue(partner_id)

                await callback.message.edit_text(
                    TEXTS['search_found'],
                    reply_markup=kb.get_chat_menu()
                )

                # Уведомляем партнера
                try:
                    await callback.bot.send_message(
                        chat_id=partner_id,
                        text=TEXTS['search_found'],
                        reply_markup=kb.get_chat_menu()
                    )
                except Exception as e:
                    logging.error(f"Не удалось уведомить {partner_id}: {e}")
                return

        # Если за 30 секунд не нашли
        queue.remove_from_queue(user.id)
        await callback.message.edit_text(
            TEXTS['search_not_found'],
            reply_markup=kb.get_main_menu()
        )

    await callback.answer()


@router.callback_query(F.data == "cancel_search")
async def handle_cancel_search(callback: CallbackQuery):
    """Отмена поиска"""
    user = callback.from_user

    if queue.is_in_queue(user.id):
        queue.remove_from_queue(user.id)
        await callback.message.edit_text(
            TEXTS['search_cancel'],
            reply_markup=kb.get_main_menu()
        )
    else:
        await callback.answer(TEXTS['error_not_in_search'], show_alert=True)

    await callback.answer()


@router.callback_query(F.data == "stop_chat")
async def handle_stop_chat(callback: CallbackQuery):
    """Выход из чата"""
    user = callback.from_user

    if chats.is_in_chat(user.id):
        partner_id = chats.end_chat(user.id)

        await callback.message.edit_text(
            TEXTS['chat_leave'],
            reply_markup=kb.get_main_menu()
        )

        # Уведомляем собеседника
        if partner_id:
            try:
                await callback.bot.send_message(
                    chat_id=partner_id,
                    text=TEXTS['chat_partner_left'],
                    reply_markup=kb.get_main_menu()
                )
            except Exception as e:
                logging.error(f"Не удалось уведомить {partner_id}: {e}")
    else:
        await callback.answer(TEXTS['error_not_in_chat'], show_alert=True)

    await callback.answer()


@router.callback_query(F.data == "help")
async def handle_help(callback: CallbackQuery):
    """Показать помощь"""
    await callback.message.edit_text(
        TEXTS['help'],
        reply_markup=kb.get_help_menu()
    )
    await callback.answer()


# ========== СООБЩЕНИЯ ==========

@router.message(F.text)
async def handle_message(message: Message):
    """Обработка всех текстовых сообщений"""
    user = message.from_user
    text = message.text

    # Проверяем, в чате ли пользователь
    partner_id = chats.get_partner(user.id)

    if partner_id:
        # Пересылаем сообщение собеседнику
        try:
            await message.bot.send_message(
                chat_id=partner_id,
                text=text
            )
            logging.info(f"Сообщение от {user.id} -> {partner_id}: {text[:50]}...")
        except Exception as e:
            # Если не удалось отправить (например, собеседник заблокировал бота)
            logging.error(f"Не удалось отправить сообщение: {e}")

            # Завершаем чат
            chats.end_chat(user.id)
            chats.end_chat(partner_id)

            await message.answer(
                "❌ Собеседник недоступен. Чат завершен.",
                reply_markup=kb.get_main_menu()
            )
    else:
        # Если не в чате, предлагаем начать поиск
        await message.answer(
            TEXTS['error_not_in_chat'],
            reply_markup=kb.get_main_menu()
        )


# ========== АДМИН КОМАНДЫ ==========

@router.message(Command("stats"))
async def cmd_stats(message: Message):
    """Статистика бота (только для админа)"""
    user = message.from_user

    if ADMIN_ID and str(user.id) != ADMIN_ID:
        await message.answer("Эта команда только для администратора.")
        return

    queue_length = queue.get_queue_length()
    # Здесь можно добавить больше статистики

    stats_text = f"""
📊 **Статистика бота**

👥 В поиске: {queue_length} человек
⏰ Время: {datetime.now().strftime('%H:%M:%S')}

"""

    await message.answer(stats_text)


@router.message(Command("admin_stats"))
async def cmd_admin_stats(message: Message):
    """Расширенная статистика для админа"""
    user = message.from_user

    if not ADMIN_ID or str(user.id) != ADMIN_ID:
        await message.answer("❌ Доступ запрещен.")
        return

    queue_length = queue.get_queue_length()

    admin_text = f"""
👑 **Админ-статистика**

🔍 В очереди поиска: {queue_length}
🕐 Серверное время: {datetime.now()}

**Redis:**
- Очередь: search_queue
- Чаты: chat:* 

**Команды:**
/clear_queue - очистить очередь поиска
"""

    await message.answer(admin_text)


@router.message(Command("clear_queue"))
async def cmd_clear_queue(message: Message):
    """Очистить очередь поиска (админ)"""
    user = message.from_user

    if not ADMIN_ID or str(user.id) != ADMIN_ID:
        await message.answer("❌ Доступ запрещен.")
        return

    queue.clear_queue()
    await message.answer("✅ Очередь поиска очищена.")
