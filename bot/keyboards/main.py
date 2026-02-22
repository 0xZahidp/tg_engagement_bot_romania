# bot/keyboards/main.py
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

BTN_CHECKIN = "✅ Check-in zilnic"
BTN_STATUS = "📌 Statusul meu"
BTN_QUIZ = "🧠 Quiz"
BTN_POLL = "📊 Sondaj"
BTN_SCREENSHOT = "🖼 Captură ecran"
BTN_SPIN = "🎰 Învârte roata"
BTN_LEADERBOARD = "🏆 Clasament"
BTN_REFERRAL = "👥 Invitați"   # NEW


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_CHECKIN), KeyboardButton(text=BTN_STATUS)],
            [KeyboardButton(text=BTN_QUIZ), KeyboardButton(text=BTN_POLL)],
            [KeyboardButton(text=BTN_SCREENSHOT), KeyboardButton(text=BTN_SPIN)],
            [KeyboardButton(text=BTN_LEADERBOARD), KeyboardButton(text=BTN_REFERRAL)],
        ],
        resize_keyboard=True,
        input_field_placeholder="Alege o opțiune…",
        selective=False,
        one_time_keyboard=False,
    )