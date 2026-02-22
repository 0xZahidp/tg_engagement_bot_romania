from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from bot.config.settings import Settings
from bot.database.models import User
from bot.database.repo.screenshot_repo import create_submission_once
from bot.services.auth import AuthService
from bot.database.repo.config_repo import get_config
from bot.utils.reply import reply_safe
from bot.keyboards.open_bot import open_bot_kb

log = logging.getLogger(__name__)
router = Router()


class ScreenshotStates(StatesGroup):
    waiting_photo = State()


def _utc_today():
    return datetime.now(tz=ZoneInfo("UTC")).date()


def _review_kb(submission_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🧑‍⚖️ Revendică", callback_data=f"ss:claim:{submission_id}")],
            [
                InlineKeyboardButton(text="✅ Aprobă", callback_data=f"ss:approve:{submission_id}"),
                InlineKeyboardButton(text="❌ Respinge", callback_data=f"ss:reject:{submission_id}"),
            ],
        ]
    )


async def _ensure_user(session: AsyncSession, settings: Settings, message: Message) -> User | None:
    tg = message.from_user
    if not tg:
        return None

    auth = AuthService(settings)
    await auth.resolve_by_telegram(
        session=session,
        telegram_id=tg.id,
        username=tg.username,
        first_name=tg.first_name,
        last_name=tg.last_name,
    )

    res = await session.execute(select(User).where(User.telegram_id == tg.id))
    return res.scalar_one_or_none()


@router.message(F.text.in_({"🖼 Captură ecran", "/screenshot"}))
async def screenshot_entry(message: Message, state: FSMContext, settings: Settings) -> None:
    # 🚫 FSM blocat în grupuri
    if message.chat.type != "private":
        await message.answer(
            "🖼 <b>Trimiterea capturii de ecran este disponibilă doar în chat privat.</b>\n\n"
            "Te rugăm să deschizi botul și să trimiți captura acolo.",
            parse_mode="HTML",
            reply_markup=open_bot_kb(settings.bot_username),
        )
        return

    # ✅ Chat privat → pornește FSM
    await state.set_state(ScreenshotStates.waiting_photo)
    await reply_safe(
        message,
        "🖼 <b>Task Captură de ecran</b>\n\n"
        "Trimite <b>o singură</b> fotografie acum.\n"
        "✅ 1 trimitere pe zi (UTC)\n\n"
        "Anulare: /cancel",
        parse_mode="HTML",
    )


@router.message(F.text == "/cancel")
async def screenshot_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await reply_safe(message, "✅ Anulat.")


@router.message(ScreenshotStates.waiting_photo, F.photo)
async def screenshot_receive_photo(
    message: Message,
    state: FSMContext,
    settings: Settings,
    session: AsyncSession,
    bot,
) -> None:
    user = await _ensure_user(session, settings, message)
    if not user:
        await reply_safe(message, "⚠️ Te rugăm să încerci din nou.")
        return

    photo = message.photo[-1]
    image_file_id = photo.file_id
    platform_uid = str(message.from_user.id)
    today = _utc_today()

    created, sub = await create_submission_once(
        session,
        user_id=user.id,
        day_utc=today,
        platform_uid=platform_uid,
        image_file_id=image_file_id,
        group_chat_id=message.chat.id,
        group_message_id=message.message_id,
    )

    if not created:
        await session.rollback()
        await state.clear()
        await reply_safe(message, "ℹ️ Ai trimis deja o captură de ecran pentru astăzi (UTC).")
        return

    await session.commit()
    await state.clear()

    cfg = await get_config(session)
    if not cfg.screenshot_enabled:
        await reply_safe(message, "ℹ️ Task-ul de captură de ecran este dezactivat momentan de administratori.")
        return

    review_chat_id = settings.admin_review_chat_id or settings.group_id
    if not review_chat_id:
        await reply_safe(message, "✅ Trimis, dar chat-ul de verificare pentru administratori nu este configurat.")
        return

    caption = (
        "🖼 <b>Verificare captură de ecran</b>\n\n"
        f"👤 <b>Utilizator:</b> @{user.username or 'necunoscut'}\n"
        f"🗓 <b>Zi (UTC):</b> {today.isoformat()}\n"
        f"🆔 <b>ID Trimitere:</b> {sub.id}\n"
        f"⭐ <b>Puncte la aprobare:</b> {cfg.screenshot_points}"
    )

    try:
        m = await bot.send_photo(
            chat_id=review_chat_id,
            photo=image_file_id,
            caption=caption,
            reply_markup=_review_kb(sub.id),
            parse_mode="HTML",
        )
        from bot.database.repo.screenshot_repo import set_admin_post_meta

        await set_admin_post_meta(
            session,
            submission_id=sub.id,
            admin_chat_id=m.chat.id,
            admin_message_id=m.message_id,
        )
        await session.commit()
    except Exception:
        log.exception("Failed to send screenshot to review chat")

    await reply_safe(message, "✅ Captura de ecran a fost trimisă! Va fi verificată de administratori.")