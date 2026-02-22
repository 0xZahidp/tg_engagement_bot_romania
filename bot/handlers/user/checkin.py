# bot/handlers/user/checkin.py
from __future__ import annotations

import html

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.services.checkin import CheckinService
from bot.utils.dates import utc_today
from bot.utils.ensure_user import ensure_user
from bot.utils.reply import reply_safe

router = Router()

CHECKIN_BUTTON_TEXT = "✅ Check-in zilnic"


@router.message(Command("checkin"))
@router.message(lambda m: (m.text or "").strip() == CHECKIN_BUTTON_TEXT)
async def checkin(message: Message, session: AsyncSession) -> None:
    user = await ensure_user(session, message)

    day_utc = utc_today()
    res = await CheckinService.checkin(session, user_id=user.id, day_utc=day_utc)

    if res.already:
        text = (
            "✅ <b>Ai făcut deja check-in astăzi</b>\n"
            f"• Puncte săptămânale: <b>{res.week_points}</b>\n"
            f"• Serie săptămânală: <b>{res.week_streak}</b>\n\n"
            "Revino mâine (UTC)."
        )
    else:
        text = (
            "🔥 <b>Check-in realizat cu succes!</b>\n"
            f"• +<b>{res.points_awarded}</b> puncte\n"
            f"• Puncte săptămânale: <b>{res.week_points}</b>\n"
            f"• Serie săptămânală: <b>{res.week_streak}</b>"
        )

    await reply_safe(
        message,
        html.unescape(text),
        parse_mode="HTML",
    )