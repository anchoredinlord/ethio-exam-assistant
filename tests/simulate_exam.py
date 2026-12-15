"""
Local simulation of the full exam flow without Telegram.

Creates a real exam session in PostgreSQL, then calls the real handler
code with a fake query object, answering every question, and prints
exactly what Telegram would have received. Any exception in the
handlers is printed in full — this is how we find invisible failures.

Run:  venv/bin/python tests/simulate_exam.py
"""

import asyncio
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database.connection import get_db_session
from app.repositories.user_repository import UserRepository
from app.services.exam_service import ExamService
from app.bot.handlers import quiz_handler


class FakeButton:
    def __init__(self, text, callback_data):
        self.text, self.callback_data = text, callback_data


class FakeMessage:
    def __init__(self):
        self.sent = []

    async def reply_text(self, text, parse_mode=None, reply_markup=None):
        buttons = [b.text for row in (reply_markup.inline_keyboard if reply_markup else []) for b in row]
        self.sent.append(("NEW MESSAGE", text[:120], buttons))
        print(">>> NEW MESSAGE SENT")
        print("    ", text[:200].replace("\n", " | "))
        print("     buttons:", buttons)


class FakeUser:
    id = 6121731599


class FakeQuery:
    def __init__(self):
        self.edits = []
        self.toasts = []
        self.message = FakeMessage()
        self.from_user = FakeUser()

    async def answer(self, text=None, *a, **k):
        self.toasts.append(text)
        print(f">>> TOAST (disappears silently): {text}")

    async def edit_message_text(self, text=None, parse_mode=None, reply_markup=None):
        buttons = [b.text for row in (reply_markup.inline_keyboard if reply_markup else []) for b in row]
        self.edits.append((text, buttons))
        print(">>> MESSAGE EDITED (visible to student)")
        print("    ", (text or "")[:200].replace("\n", " | "))
        print("     buttons:", buttons)


async def main():
    async with get_db_session() as session:
        user = await UserRepository(session).get_by_telegram_id(6121731599)
        if user is None:
            print("No user found — send /start once, then rerun.")
            return
        service = ExamService(session)
        qs, first_q = await service.start_exam(user.id, "Biology", "mixed")
        print(f"Exam session {qs.id} created with {qs.total_questions} questions")
        exam_session_id = qs.id
        question_ids = list(qs.question_ids)

    print("\n--- Simulating answers to all questions via the REAL handler ---\n")
    query = FakeQuery()
    for i, _ in enumerate(question_ids):
        print(f"Answering question {i + 1}/{len(question_ids)} ...")
        try:
            await quiz_handler.handle_answer(
                query, exam_session_id, ["A", "B", "C", "D"][i % 4]
            )
        except Exception:
            print("!!! UNCAUGHT EXCEPTION IN HANDLER:")
            traceback.print_exc()
            return

    print("\n--- Summary ---")
    print("Message edits (visible):", len(query.edits))
    print("Toasts (invisible):", len(query.toasts))
    print("New messages:", len(query.message.sent))

    # MarkdownV2 validation: every reserved '.' must be preceded by a backslash.
    import re
    bad = [t[:60] for t, _ in query.edits if re.search(r"(?<!\\)\.", t or "")]
    if bad:
        print("!!! MARKDOWNV2 VIOLATION — unescaped '.' found in:", bad)
    else:
        print("MarkdownV2 dot-escaping valid in all rendered screens")

    last_buttons = query.edits[-1][1] if query.edits else query.message.sent[-1][2] if query.message.sent else []
    print("Final screen buttons:", last_buttons)
    if not any("Review" in b for b in last_buttons):
        print("\n!!! REVIEW BUTTON MISSING FROM FINAL SCREEN — reproduction confirmed")


asyncio.run(main())
