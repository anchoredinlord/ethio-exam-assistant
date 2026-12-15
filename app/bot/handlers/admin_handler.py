"""
Admin handlers — question generation, review queue, and platform stats.

Commands (admin-only, checked against users.is_admin):
  /genquestions SUBJECT | TOPIC | COUNT | DIFFICULTY
      Ask Groq to draft multiple-choice questions. They are stored
      UNVERIFIED — invisible to students until approved.
  /reviewqueue
      Browse unverified questions three at a time with Approve/Reject
      buttons; approve publishes immediately.
  /verify <question_id>   /reject <question_id>
      Command shortcuts for the same actions.
  /stats
      Platform-wide counts for monitoring.

Security model:
  Every handler resolves the caller's DB user and requires is_admin.
  Admin status is granted at registration when the Telegram ID is in
  ADMIN_TELEGRAM_IDS (see UserRepository.get_or_create), so the check
  here is the single enforcement point for these commands.
"""

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

from app.database.connection import get_db_session
from app.repositories.user_repository import UserRepository
from app.repositories.subject_repository import SubjectRepository
from app.repositories.question_repository import QuestionRepository
from app.repositories.stats_repository import StatsRepository
from app.services.ai_service import ai_service
from app.bot.keyboards.main_menu import (
    queue_item_keyboard,
    queue_navigation_keyboard,
    back_to_menu_keyboard,
)
from app.bot.messages.templates import (
    ADMIN_ONLY,
    ADMIN_GEN_USAGE,
    ADMIN_GEN_STARTED,
    ADMIN_GEN_DONE,
    ADMIN_GEN_ALL_DUPLICATES,
    ADMIN_GEN_FAILED,
    ADMIN_QUEUE_EMPTY,
    ADMIN_QUEUE_HEADER,
    ADMIN_QUEUE_ITEM,
    ADMIN_QUEUE_FOOTER,
    ADMIN_VERIFIED,
    ADMIN_REJECTED,
    ADMIN_MISSING_Q,
    ADMIN_STATS,
)
from app.core.logging import get_logger

logger = get_logger(__name__)

QUEUE_PAGE_SIZE = 3


def _esc(text: str) -> str:
    special = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in str(text))


async def _require_admin(telegram_id: int):
    """Return the admin's DB user row, or None if the caller is not an admin."""
    async with get_db_session() as session:
        user = await UserRepository(session).get_by_telegram_id(telegram_id)
    if user is None or not user.is_admin:
        return None
    return user


# ── /genquestions ─────────────────────────────────────────────────────────────

async def genquestions_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    tg_user = update.effective_user
    if tg_user is None:
        return
    if await _require_admin(tg_user.id) is None:
        await update.message.reply_text(ADMIN_ONLY, parse_mode=ParseMode.MARKDOWN_V2)
        return

    args = " ".join(context.args or []).split("|")
    if len(args) != 4 or not all(a.strip() for a in args):
        await update.message.reply_text(
            ADMIN_GEN_USAGE, parse_mode=ParseMode.MARKDOWN_V2
        )
        return

    subject_name, topic_name, count_raw, difficulty = (a.strip() for a in args)

    if not count_raw.isdigit() or not 1 <= int(count_raw) <= 10:
        await update.message.reply_text(
            "⚠️ COUNT must be a number between 1 and 10\\.",
            parse_mode=ParseMode.MARKDOWN_V2,
        )
        return
    count = int(count_raw)

    if difficulty not in ("easy", "medium", "hard"):
        await update.message.reply_text(
            "⚠️ DIFFICULTY must be easy, medium, or hard\\.",
            parse_mode=ParseMode.MARKDOWN_V2,
        )
        return

    async with get_db_session() as session:
        subject = await SubjectRepository(session).get_by_name(subject_name)
        if subject is None:
            await update.message.reply_text(
                f"⚠️ Subject '{_esc(subject_name)}' not found\\.",
                parse_mode=ParseMode.MARKDOWN_V2,
            )
            return

    await update.message.reply_text(
        ADMIN_GEN_STARTED.format(
            count=count, subject=_esc(subject_name), topic=_esc(topic_name)
        ),
        parse_mode=ParseMode.MARKDOWN_V2,
    )

    generated = await ai_service.generate_questions(
        subject=subject_name, topic=topic_name,
        difficulty=difficulty, count=count,
    )
    if not generated:
        await update.message.reply_text(
            ADMIN_GEN_FAILED, parse_mode=ParseMode.MARKDOWN_V2
        )
        return

    created = skipped = rejected = 0
    async with get_db_session() as session:
        subject_repo = SubjectRepository(session)
        question_repo = QuestionRepository(session)

        subject = await subject_repo.get_by_name(subject_name)

        # Tag generated questions with a Topic row so the upcoming
        # chapter-based practice feature inherits the classification.
        topic = None
        for t in await subject_repo.get_topics_for_subject(subject.id):
            if t.name.lower() == topic_name.lower():
                topic = t
                break
        if topic is None:
            topic = await subject_repo.create_topic_row(
                subject_id=subject.id, name=topic_name
            )

        for q in generated:
            text = q.get("question_text", "").strip()
            if not text:
                rejected += 1
                continue
            if await question_repo.exists_text(subject.id, text):
                skipped += 1
                continue
            await question_repo.create(
                subject_id=subject.id,
                question_text=text,
                option_a=q["option_a"], option_b=q["option_b"],
                option_c=q["option_c"], option_d=q["option_d"],
                correct_option=q["correct_option"],
                difficulty=difficulty,
                explanation=q.get("explanation", ""),
                topic_id=topic.id,
                source="AI Generated (unreviewed)",
                is_verified=False,
                is_ai_generated=True,
            )
            created += 1

    if created == 0 and skipped > 0 and rejected == 0:
        await update.message.reply_text(
            ADMIN_GEN_ALL_DUPLICATES,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )
    else:
        await update.message.reply_text(
            ADMIN_GEN_DONE.format(
                created=created, skipped=skipped, rejected=rejected
            ),
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )
    logger.info(
        "admin_generated_questions",
        subject=subject_name, topic=topic_name,
        created=created, skipped=skipped, rejected=rejected,
    )


# ── /reviewqueue ──────────────────────────────────────────────────────────────

async def reviewqueue_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    tg_user = update.effective_user
    if tg_user is None:
        return
    if await _require_admin(tg_user.id) is None:
        await update.message.reply_text(ADMIN_ONLY, parse_mode=ParseMode.MARKDOWN_V2)
        return
    await _render_queue(update.message.reply_text, offset=0)


async def show_queue_callback(query, offset: int) -> None:
    """Render the queue page for the queue:<offset> callback."""
    await _render_queue(query.edit_message_text, offset=offset)


async def _render_queue(send, offset: int) -> None:
    async with get_db_session() as session:
        repo = QuestionRepository(session)
        total = await repo.count_unverified()
        items = await repo.list_unverified(limit=QUEUE_PAGE_SIZE, offset=offset)

    if total == 0:
        await send(ADMIN_QUEUE_EMPTY, parse_mode=ParseMode.MARKDOWN_V2)
        return

    offset = max(0, offset)
    text = ADMIN_QUEUE_HEADER.format(shown=len(items), total=total)
    for i, q in enumerate(items, start=1):
        explanation = (q.explanation or "").strip()
        if len(explanation) > 200:
            explanation = explanation[:200] + "…"
        text += ADMIN_QUEUE_ITEM.format(
            index=offset + i,
            question=_esc(q.question_text),
            a=_esc(q.option_a), b=_esc(q.option_b),
            c=_esc(q.option_c), d=_esc(q.option_d),
            correct=q.correct_option,
            difficulty=q.difficulty,
            subject=_esc(q.subject.name if q.subject else "?"),
            explanation=_esc(explanation),
        )
    text += ADMIN_QUEUE_FOOTER

    from telegram import InlineKeyboardMarkup
    rows = [
        row
        for q in items
        for row in queue_item_keyboard(q.id, offset).inline_keyboard
    ]
    rows += queue_navigation_keyboard(offset, QUEUE_PAGE_SIZE, total).inline_keyboard

    await send(
        text,
        parse_mode=ParseMode.MARKDOWN_V2,
        reply_markup=InlineKeyboardMarkup(rows),
    )


# ── Approve / Reject ─────────────────────────────────────────────────────────

async def approve_question(query, question_id: int, offset: int = 0) -> None:
    async with get_db_session() as session:
        repo = QuestionRepository(session)
        q = await repo.get_unverified(question_id)
        if q is None:
            await query.answer(f"Question {question_id} not found or already reviewed.")
            return
        await repo.set_verified(q)
    await query.answer(f"Question {question_id} approved.")
    await _refresh_queue(query, offset)


async def reject_question(query, question_id: int, offset: int = 0) -> None:
    async with get_db_session() as session:
        repo = QuestionRepository(session)
        q = await repo.get_unverified(question_id)
        if q is None:
            await query.answer(f"Question {question_id} not found or already reviewed.")
            return
        await repo.deactivate(q)
    await query.answer(f"Question {question_id} rejected.")
    await _refresh_queue(query, offset)


async def _refresh_queue(query, offset: int) -> None:
    """Re-render the review queue in place after an approve/reject action."""
    async with get_db_session() as session:
        remaining = await QuestionRepository(session).count_unverified()

    if remaining == 0:
        await query.edit_message_text(
            ADMIN_QUEUE_EMPTY,
            parse_mode=ParseMode.MARKDOWN_V2,
            reply_markup=back_to_menu_keyboard(),
        )
        return

    # Keep the page clamped to the shrunken queue.
    async with get_db_session() as session:
        repo = QuestionRepository(session)
        page = await repo.list_unverified(limit=QUEUE_PAGE_SIZE, offset=offset)
        if not page and offset > 0:
            offset = max(0, offset - QUEUE_PAGE_SIZE)

    await _render_queue(query.edit_message_text, offset=offset)


async def verify_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _review_command(update, context, approve=True)


async def reject_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _review_command(update, context, approve=False)


async def _review_command(update: Update, context, approve: bool) -> None:
    tg_user = update.effective_user
    if tg_user is None:
        return
    if await _require_admin(tg_user.id) is None:
        await update.message.reply_text(ADMIN_ONLY, parse_mode=ParseMode.MARKDOWN_V2)
        return
    args = context.args or []
    if not args or not args[0].isdigit():
        await update.message.reply_text(
            "⚠️ Usage: /verify 123  or  /reject 123",
        )
        return
    qid = int(args[0])
    async with get_db_session() as session:
        repo = QuestionRepository(session)
        q = await repo.get_unverified(qid)
        if q is None:
            await update.message.reply_text(
                ADMIN_MISSING_Q.format(qid=qid),
                parse_mode=ParseMode.MARKDOWN_V2,
            )
            return
        if approve:
            await repo.set_verified(q)
        else:
            await repo.deactivate(q)
    await update.message.reply_text(
        ADMIN_VERIFIED.format(qid=qid) if approve else ADMIN_REJECTED.format(qid=qid),
        parse_mode=ParseMode.MARKDOWN_V2,
    )


# ── /stats ────────────────────────────────────────────────────────────────────

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    tg_user = update.effective_user
    if tg_user is None:
        return
    if await _require_admin(tg_user.id) is None:
        await update.message.reply_text(ADMIN_ONLY, parse_mode=ParseMode.MARKDOWN_V2)
        return

    async with get_db_session() as session:
        repo = StatsRepository(session)
        counts = await repo.platform_counts()
        per_subject = await repo.verified_per_subject()

    lines = "".join(
        f"• {_esc(name)}: {count}\n" for name, count in per_subject
    ) or "• none\n"

    await update.message.reply_text(
        ADMIN_STATS.format(
            users=counts["users"],
            verified=counts["verified"],
            unverified=counts["unverified"],
            sessions=counts["sessions"],
            answers=counts["answers"],
            ai_logs=counts["ai_logs"],
            per_subject=lines,
        ),
        parse_mode=ParseMode.MARKDOWN_V2,
    )
