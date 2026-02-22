from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.utils.ensure_user import ensure_user
from bot.utils.reply import reply_safe

router = Router()


def _get_user_telegram_id(db_user: object, msg: Message) -> int:
    # Verifică câmpuri posibile din model
    for attr in ("tg_id", "telegram_id", "user_id"):
        if hasattr(db_user, attr):
            v = getattr(db_user, attr)
            if isinstance(v, int):
                return v
    # Fallback la Telegram update user id
    return int(msg.from_user.id)


@router.message(Command("whoami"))
async def whoami(message: Message, session: AsyncSession) -> None:
    u = await ensure_user(session, message)

    telegram_id = _get_user_telegram_id(u, message)
    username = f"@{message.from_user.username}" if message.from_user.username else "(fără username)"

    # Dacă stochezi rolul diferit, păstrează logica ta
    role = getattr(u, "role", "utilizator")

    text = (
        "👤 <b>Identitatea ta</b>\n"
        f"• ID Telegram: <code>{telegram_id}</code>\n"
        f"• Username: {username}\n"
        f"• Rol: {role}\n"
    )

    await reply_safe(
        message,
        text,
        parse_mode="HTML",
    )