from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_main_menu():
    """Главное меню"""
    buttons = [
        [InlineKeyboardButton(text="🔍 Найти собеседника", callback_data="search")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_chat_menu():
    """Меню во время чата"""
    buttons = [
        [InlineKeyboardButton(text="🚪 Выйти из чата", callback_data="stop_chat")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_search_menu():
    """Меню поиска"""
    buttons = [
        [InlineKeyboardButton(text="❌ Отменить поиск", callback_data="cancel_search")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def get_help_menu():
    """Меню помощи"""
    buttons = [
        [InlineKeyboardButton(text="🔍 Начать поиск", callback_data="search")],
        [InlineKeyboardButton(text="🚪 Выйти из чата", callback_data="stop_chat")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)