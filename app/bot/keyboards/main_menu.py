"""
Keyboard builders for the Ethio Exam Assistant bot.

Every keyboard is a function that returns an InlineKeyboardMarkup.
Callback data follows a consistent pattern:  action:value
  e.g.  "subject:Biology"
        "difficulty:medium"
        "answer:C"
        "explain:1"        (question_id)
        "next_question"
        "main_menu"

Keeping callback data short and structured makes handler routing simple.
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


# ── Main Menu ──────────────────────────────────────────────────────────────────

def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Four-button main menu shown after /start."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 Practice Questions", callback_data="menu:practice")],
        [InlineKeyboardButton("🎓 Exam Simulation",    callback_data="menu:exam")],
        [InlineKeyboardButton("📊 My Progress",        callback_data="menu:progress")],
        [InlineKeyboardButton("ℹ️ Help",               callback_data="menu:help")],
    ])


# ── Subject Selection ──────────────────────────────────────────────────────────

SUBJECTS = [
    ("🧬 Biology",     "Biology"),
    ("➕ Mathematics", "Mathematics"),
    ("⚛️ Physics",     "Physics"),
    ("🧪 Chemistry",   "Chemistry"),
    ("🇬🇧 English",    "English"),
]

def subject_keyboard(mode: str = "practice") -> InlineKeyboardMarkup:
    """
    Subject selection keyboard.
    mode: 'practice' or 'exam' — determines the callback prefix.
    """
    rows = []
    # Two subjects per row
    for i in range(0, len(SUBJECTS), 2):
        row = []
        for label, value in SUBJECTS[i:i+2]:
            row.append(InlineKeyboardButton(
                label,
                callback_data=f"subject:{mode}:{value}"
            ))
        rows.append(row)
    rows.append([InlineKeyboardButton("🔙 Back", callback_data="main_menu")])
    return InlineKeyboardMarkup(rows)


# ── Difficulty Selection ───────────────────────────────────────────────────────

def difficulty_keyboard(subject: str, mode: str = "practice") -> InlineKeyboardMarkup:
    """Difficulty selection shown after subject is chosen."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🟢 Easy",   callback_data=f"difficulty:{mode}:{subject}:easy"),
            InlineKeyboardButton("🟡 Medium", callback_data=f"difficulty:{mode}:{subject}:medium"),
            InlineKeyboardButton("🔴 Hard",   callback_data=f"difficulty:{mode}:{subject}:hard"),
        ],
        [InlineKeyboardButton("🔙 Back", callback_data=f"menu:{mode}")],
    ])


# ── Question Answer Buttons ────────────────────────────────────────────────────

def answer_keyboard(session_id: int) -> InlineKeyboardMarkup:
    """A / B / C / D answer buttons for a quiz question."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🅐 A", callback_data=f"answer:{session_id}:A"),
            InlineKeyboardButton("🅑 B", callback_data=f"answer:{session_id}:B"),
            InlineKeyboardButton("🅒 C", callback_data=f"answer:{session_id}:C"),
            InlineKeyboardButton("🅓 D", callback_data=f"answer:{session_id}:D"),
        ],
    ])


# ── Post-Answer Buttons ────────────────────────────────────────────────────────

def after_correct_keyboard(session_id: int) -> InlineKeyboardMarkup:
    """Shown after a correct answer — just move on."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➡️ Next Question", callback_data=f"next:{session_id}")],
    ])


def after_incorrect_keyboard(session_id: int, question_id: int) -> InlineKeyboardMarkup:
    """Shown after a wrong answer — offer explanation or skip."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🤖 Explain Answer", callback_data=f"explain:{session_id}:{question_id}")],
        [InlineKeyboardButton("➡️ Next Question",  callback_data=f"next:{session_id}")],
    ])


def after_explanation_keyboard(session_id: int) -> InlineKeyboardMarkup:
    """Shown after an AI explanation is delivered."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➡️ Next Question", callback_data=f"next:{session_id}")],
    ])


# ── Quiz Complete ──────────────────────────────────────────────────────────────

def quiz_complete_keyboard(subject: str) -> InlineKeyboardMarkup:
    """Options shown on the results screen after a quiz finishes."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Practice Again",    callback_data=f"subject:practice:{subject}")],
        [InlineKeyboardButton("📚 Choose Subject",    callback_data="menu:practice")],
        [InlineKeyboardButton("📊 View Progress",     callback_data="menu:progress")],
        [InlineKeyboardButton("🏠 Main Menu",         callback_data="main_menu")],
    ])


# ── Back / Cancel ──────────────────────────────────────────────────────────────

def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")],
    ])


# ── Exam-specific keyboards ────────────────────────────────────────────────────

def exam_difficulty_keyboard(subject: str) -> InlineKeyboardMarkup:
    """Difficulty keyboard for exam mode — includes Mixed option."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🟢 Easy",    callback_data=f"difficulty:exam:{subject}:easy"),
            InlineKeyboardButton("🟡 Medium",  callback_data=f"difficulty:exam:{subject}:medium"),
        ],
        [
            InlineKeyboardButton("🔴 Hard",    callback_data=f"difficulty:exam:{subject}:hard"),
            InlineKeyboardButton("🎲 Mixed",   callback_data=f"difficulty:exam:{subject}:mixed"),
        ],
        [InlineKeyboardButton("🔙 Back", callback_data="menu:exam")],
    ])


def exam_answer_keyboard(session_id: int) -> InlineKeyboardMarkup:
    """Answer buttons for exam mode — no feedback labels."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("A", callback_data=f"answer:{session_id}:A"),
            InlineKeyboardButton("B", callback_data=f"answer:{session_id}:B"),
            InlineKeyboardButton("C", callback_data=f"answer:{session_id}:C"),
            InlineKeyboardButton("D", callback_data=f"answer:{session_id}:D"),
        ],
    ])


def exam_results_keyboard(session_id: int, subject: str) -> InlineKeyboardMarkup:
    """Buttons shown on the exam results screen."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📋 Review Answers",  callback_data=f"review:{session_id}:0")],
        [InlineKeyboardButton("🔄 Retake Exam",     callback_data=f"subject:exam:{subject}")],
        [InlineKeyboardButton("📊 View Progress",   callback_data="menu:progress")],
        [InlineKeyboardButton("🏠 Main Menu",       callback_data="main_menu")],
    ])


def review_navigation_keyboard(session_id: int, current: int, total: int) -> InlineKeyboardMarkup:
    """Previous/Next navigation for the post-exam review."""
    buttons = []
    nav_row = []

    if current > 0:
        nav_row.append(InlineKeyboardButton(
            "◀️ Previous", callback_data=f"review:{session_id}:{current - 1}"
        ))
    if current < total - 1:
        nav_row.append(InlineKeyboardButton(
            "Next ▶️", callback_data=f"review:{session_id}:{current + 1}"
        ))

    if nav_row:
        buttons.append(nav_row)

    buttons.append([InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")])
    return InlineKeyboardMarkup(buttons)


# ── Admin review-queue keyboards ─────────────────────────────────────────────

def queue_item_keyboard(question_id: int, offset: int = 0) -> InlineKeyboardMarkup:
    """Approve / reject buttons for one queued question.

    The callback carries the queue offset the button was rendered on so the
    page can be re-rendered right where the admin was reviewing.
    """
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Approve", callback_data=f"verify_q:{question_id}:{offset}"),
        InlineKeyboardButton("🗑 Reject",  callback_data=f"reject_q:{question_id}:{offset}"),
    ]])


def queue_navigation_keyboard(offset: int, page_size: int, total: int) -> InlineKeyboardMarkup:
    """Older / Newer paging for the review queue, shown once at the bottom."""
    rows = []
    nav = []
    if offset > 0:
        nav.append(InlineKeyboardButton(
            "◀ Newer", callback_data=f"queue:{max(0, offset - page_size)}"
        ))
    if offset + page_size < total:
        nav.append(InlineKeyboardButton(
            "Older ▶", callback_data=f"queue:{offset + page_size}"
        ))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")])
    return InlineKeyboardMarkup(rows)
