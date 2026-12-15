"""
All bot message text in one place.

Rules:
- Never put user-facing strings inside handler files.
- Use f-strings or .format() when personalisation is needed.
- Keep messages concise — Telegram renders them on small screens.
- Use MarkdownV2 escaping where marked (Telegram requires it).
"""

# ── Welcome & Registration ─────────────────────────────────────────────────────

WELCOME_NEW = (
    "🇪🇹 *Welcome to Ethio Exam Assistant\\!*\n\n"
    "Hello {name}\\! I'm here to help you prepare for the *Ethiopian University "
    "Entrance Examination* \\(EUEE\\)\\.\n\n"
    "📚 *What I can do for you:*\n"
    "• Practice multiple\\-choice questions\n"
    "• Test yourself across 5 subjects\n"
    "• Get AI\\-powered explanations\n"
    "• Simulate real exam conditions\n"
    "• Track your progress over time\n\n"
    "Let's start\\! Choose an option below 👇"
)

WELCOME_BACK = (
    "👋 *Welcome back, {name}\\!*\n\n"
    "Ready to continue your exam preparation\\? Choose an option below 👇"
)

# ── Main Menu ──────────────────────────────────────────────────────────────────

MAIN_MENU = (
    "🏠 *Main Menu*\n\n"
    "What would you like to do today\\?"
)

# ── Help ──────────────────────────────────────────────────────────────────────

HELP_TEXT = (
    "ℹ️ *Ethio Exam Assistant — Help*\n\n"
    "*Commands:*\n"
    "/start \\- Show main menu\n"
    "/quiz \\- Start a practice quiz\n"
    "/progress \\- View your learning statistics\n"
    "/help \\- Show this message\n\n"
    "*How to practice:*\n"
    "1\\. Tap *Practice Questions*\n"
    "2\\. Choose a subject\n"
    "3\\. Choose difficulty\n"
    "4\\. Answer questions\n"
    "5\\. Request AI explanations for wrong answers\n\n"
    "*Subjects available:*\n"
    "Biology • Mathematics • Physics • Chemistry • English\n\n"
    "*Difficulty levels:*\n"
    "🟢 Easy  •  🟡 Medium  •  🔴 Hard\n\n"
    "Your progress is saved automatically after every quiz\\."
)

# ── Subject Selection ──────────────────────────────────────────────────────────

SELECT_SUBJECT = (
    "📚 *Select a Subject*\n\n"
    "Which subject would you like to practice today\\?"
)

# ── Difficulty Selection ───────────────────────────────────────────────────────

SELECT_DIFFICULTY = (
    "⚡ *Select Difficulty*\n\n"
    "Subject: *{subject}*\n\n"
    "Choose your difficulty level:"
)

# ── Quiz ──────────────────────────────────────────────────────────────────────

QUESTION_HEADER = "📝 *Question {current} of {total}*"

QUESTION_FORMAT = (
    "{header}\n"
    "📚 Subject: {subject} \\| ⚡ {difficulty}\n\n"
    "{question_text}\n\n"
    "🅐 {option_a}\n"
    "🅑 {option_b}\n"
    "🅒 {option_c}\n"
    "🅓 {option_d}"
)

ANSWER_CORRECT = (
    "✅ *Correct\\!* Well done\\!\n\n"
    "The answer is *{option}* — {answer_text}"
)

ANSWER_INCORRECT = (
    "❌ *Incorrect*\n\n"
    "You selected *{selected}* — {selected_text}\n"
    "The correct answer is *{correct}* — {correct_text}\n\n"
    "Would you like an explanation\\?"
)

ANSWER_INCORRECT_NO_EXPLAIN = (
    "❌ *Incorrect*\n\n"
    "The correct answer is *{correct}* — {correct_text}"
)

# ── AI Explanation ─────────────────────────────────────────────────────────────

EXPLANATION_LOADING = "🤖 Generating explanation\\.\\.\\."

EXPLANATION_FORMAT = (
    "🤖 *AI Explanation*\n\n"
    "{explanation}"
)

EXPLANATION_ERROR = (
    "⚠️ Couldn't load explanation right now\\. "
    "Please try again or move to the next question\\."
)

# ── Quiz Results ──────────────────────────────────────────────────────────────

QUIZ_COMPLETE = (
    "🎉 *Quiz Complete\\!*\n\n"
    "📚 Subject: *{subject}*\n"
    "⚡ Difficulty: *{difficulty}*\n\n"
    "📊 *Your Results:*\n"
    "✅ Correct:   {correct}/{total}\n"
    "❌ Incorrect: {incorrect}/{total}\n"
    "🏆 Score:     *{percentage}%*\n\n"
    "{feedback}"
)

def quiz_feedback(percentage: float) -> str:
    """Return an encouraging feedback message based on score."""
    if percentage >= 90:
        return "🌟 *Excellent work\\!* You have a strong understanding of this topic\\."
    elif percentage >= 75:
        return "👍 *Great job\\!* Keep practising to reach the top\\."
    elif percentage >= 60:
        return "📈 *Good effort\\!* Review the topics you missed and try again\\."
    elif percentage >= 40:
        return "💪 *Keep going\\!* Regular practice will improve your score\\."
    else:
        return "📖 *Don't give up\\!* Review this subject and try again\\."

# ── Progress ──────────────────────────────────────────────────────────────────

NO_PROGRESS = (
    "📊 *Your Progress*\n\n"
    "You haven't completed any quizzes yet\\.\n\n"
    "Start a practice session to track your progress\\!"
)

PROGRESS_HEADER = "📊 *Your Learning Progress*\n\n"

PROGRESS_OVERALL = (
    "🗂 *Overall:*\n"
    "• Quizzes completed: {total_sessions}\n"
    "• Questions attempted: {total_attempted}\n"
    "• Correct answers: {total_correct}\n"
    "• Overall accuracy: {accuracy}%\n\n"
)

PROGRESS_SUBJECT_ROW = "📚 *{subject}:* {correct}/{attempted} \\({accuracy}%\\)\n"

# ── Exam Simulation ────────────────────────────────────────────────────────────

EXAM_INTRO = (
    "🎓 *Exam Simulation*\n\n"
    "This mode simulates real exam conditions:\n"
    "• No immediate feedback\n"
    "• Timed session\n"
    "• Results shown at the end\n\n"
    "Select a subject to begin:"
)

EXAM_STARTING = (
    "🎓 *Exam Starting\\!*\n\n"
    "📚 Subject: *{subject}*\n"
    "❓ Questions: *{total}*\n"
    "⏱ Time limit: *{minutes} minutes*\n\n"
    "Answer all questions\\. Good luck\\! 🍀"
)

# ── Errors & System ────────────────────────────────────────────────────────────

ERROR_GENERIC = (
    "⚠️ Something went wrong\\. Please try /start to return to the main menu\\."
)

ERROR_NO_QUESTIONS = (
    "😔 No questions available for this combination right now\\.\n\n"
    "Try a different subject or difficulty level\\."
)

SESSION_EXPIRED = (
    "⏰ Your session has expired\\.\n\n"
    "Use /start to begin a new session\\."
)

ACTION_CANCELLED = "✅ Action cancelled\\. Use /start to return to the main menu\\."


# ── Exam Simulation (additional templates) ────────────────────────────────────

EXAM_QUESTION_FORMAT = (
    "🎓 *Exam Mode* \\| Question {current} of {total}\n"
    "📚 {subject} \\| ⏱ {time_remaining}\n\n"
    "{question_text}\n\n"
    "🅐 {option_a}\n"
    "🅑 {option_b}\n"
    "🅒 {option_c}\n"
    "🅓 {option_d}"
)

EXAM_RESULTS = (
    "🎓 *Exam Complete\\!*\n\n"
    "📚 Subject: *{subject}*\n"
    "❓ Questions: *{total}*\n"
    "⏱ Time limit: *{time_limit} minutes*\n\n"
    "📊 *Your Score:*\n"
    "✅ Correct:   *{correct}/{total}*\n"
    "❌ Incorrect: *{incorrect}/{total}*\n"
    "🏆 Score:     *{percentage}%*\n\n"
    "{feedback}\n\n"
    "Tap *Review Answers* to see each question\\."
)

EXAM_REVIEW_ITEM = (
    "{status} *Q{number}:* {question}\n"
    "   Your answer: *{selected}*\n"
    "   Correct:     *{correct}*\n"
)

EXAM_EXPIRED = (
    "⏰ *Time's up\\!*\n\n"
    "Your exam time has expired\\. "
    "Here are your results based on questions answered so far\\."
)


# ── Admin commands ────────────────────────────────────────────────────────────

ADMIN_ONLY = (
    "🔒 This command is for administrators only\\."
)

ADMIN_GEN_USAGE = (
    "🛠 *Generate Questions*\n\n"
    "Usage:\n"
    "/genquestions SUBJECT \\| TOPIC \\| COUNT \\| DIFFICULTY\n\n"
    "Example:\n"
    "/genquestions Biology \\| Cell Division \\| 5 \\| medium\n\n"
    "Questions are created as *unverified* — review them with /reviewqueue "
    "before students can see them\\."
)

ADMIN_GEN_STARTED = "🤖 Generating {count} {subject} questions on {topic}\\.\\.\\."

ADMIN_GEN_DONE = (
    "✅ *Generation complete*\n\n"
    "Created: *{created}* question\\(s\\)\n"
    "Skipped duplicates: *{skipped}*\n"
    "Rejected by format check: *{rejected}*\n\n"
    "All created questions are *unverified*\\. "
    "Use /reviewqueue to review and approve them\\."
)

ADMIN_GEN_FAILED = (
    "⚠️ Generation failed after retries — this is usually a temporary "
    "Groq rate limit on the free tier\\.\n\n"
    "Wait about a minute and try again, or request fewer questions "
    "\\(e\\.g\\. count 3\\)\\."
)

ADMIN_GEN_ALL_DUPLICATES = (
    "♻️ *No new questions stored\\.*\n\n"
    "Every generated question already exists in this subject "
    "\\(identical wording\\)\\.\n\n"
    "Try a different topic or difficulty to get fresh questions\\."
)

ADMIN_QUEUE_EMPTY = (
    "📭 *Review queue is empty\\.*\n\n"
    "Generate new questions with /genquestions\\."
)

ADMIN_QUEUE_HEADER = "🛠 *Review Queue — {shown} of {total} unverified*\n\n"

ADMIN_QUEUE_ITEM = (
    "{index}\\. *{question}*\n"
    "🅐 {a}\n🅑 {b}\n🅒 {c}\n🅓 {d}\n"
    "✅ Correct: {correct} \\| ⚡ {difficulty} \\| 📚 {subject}\n"
    "📖 {explanation}\n\n"
)

ADMIN_QUEUE_FOOTER = (
    "Approve or reject each question below\\. "
    "Approved questions immediately become visible to students\\."
)

ADMIN_VERIFIED = (
    "✅ Question {qid} approved and published to students\\."
)

ADMIN_REJECTED = (
    "🗑 Question {qid} rejected and deactivated\\."
)

ADMIN_MISSING_Q = (
    "⚠️ Question {qid} was not found or is already reviewed\\."
)

ADMIN_STATS = (
    "📈 *Platform Statistics*\n\n"
    "👥 Users: *{users}*\n"
    "❓ Questions verified: *{verified}*\n"
    "🕐 Questions awaiting review: *{unverified}*\n"
    "🗂 Quiz sessions: *{sessions}*\n"
    "✍️ Answers recorded: *{answers}*\n"
    "🤖 AI explanations logged: *{ai_logs}*\n\n"
    "📚 *Per subject \\(verified questions\\):*\n{per_subject}"
)
