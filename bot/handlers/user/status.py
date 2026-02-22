from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.models import DailyActionType
from bot.services.task_progress import TaskProgressService
from bot.utils.dates import utc_today
from bot.utils.ensure_user import ensure_user
from bot.utils.reply import reply_safe

router = Router()

STATUS_BUTTON_TEXT = "📌 Statusul meu"


@router.message(Command("status"))
@router.message(lambda m: (m.text or "").strip() == STATUS_BUTTON_TEXT)
async def status_cmd(message: Message, session: AsyncSession) -> None:
    user = await ensure_user(session, message)
    day_utc = utc_today()

    done = await TaskProgressService.done_set(
        session, user_id=user.id, day_utc=day_utc
    )

    def ok(t: DailyActionType) -> str:
        return "✅" if t.value in done else "❌"

    text = (
        "📌 <b>Progresul de astăzi (UTC)</b>\n"
        f"• Check-in zilnic: {ok(DailyActionType.CHECKIN)}\n"
        f"• Quiz: {ok(DailyActionType.QUIZ)}\n"
        f"• Sondaj: {ok(DailyActionType.POLL_VOTE)}\n"
        f"• Captură ecran: {ok(DailyActionType.SCREENSHOT)}\n"
        f"• Învârte roata: {ok(DailyActionType.SPIN)}\n"
    )

    await reply_safe(
        message,
        text,
        parse_mode="HTML",
    )