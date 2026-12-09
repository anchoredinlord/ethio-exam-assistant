"""
Seed initial subjects and topics.

Run once after `alembic upgrade head`:
    python scripts/seed_subjects.py

Safe to run multiple times — uses INSERT ... ON CONFLICT DO NOTHING.
"""

import asyncio
import sys
from pathlib import Path

# Make the project root importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text
from app.database.connection import get_db_session
from app.models.subject import Subject
from app.models.topic import Topic
from app.core.logging import setup_logging, get_logger

setup_logging()
logger = get_logger(__name__)

SUBJECTS_AND_TOPICS = [
    {
        "name": "Biology",
        "description": "Life sciences — cells, genetics, ecology, human biology",
        "topics": [
            "Cell Biology and Cell Division",
            "Genetics and Heredity",
            "Human Anatomy and Physiology",
            "Ecology and Environment",
            "Evolution and Natural Selection",
            "Plant Biology",
            "Microbiology",
        ],
    },
    {
        "name": "Mathematics",
        "description": "Pure and applied mathematics for university entrance",
        "topics": [
            "Algebra and Functions",
            "Geometry and Trigonometry",
            "Calculus — Differentiation",
            "Calculus — Integration",
            "Statistics and Probability",
            "Number Theory",
            "Sequences and Series",
        ],
    },
    {
        "name": "Physics",
        "description": "Classical and modern physics",
        "topics": [
            "Mechanics and Motion",
            "Forces and Newton's Laws",
            "Energy, Work and Power",
            "Waves and Optics",
            "Electricity and Magnetism",
            "Thermodynamics",
            "Modern Physics",
        ],
    },
    {
        "name": "Chemistry",
        "description": "General, organic, and physical chemistry",
        "topics": [
            "Atomic Structure and Periodic Table",
            "Chemical Bonding",
            "Stoichiometry and Reactions",
            "Acids, Bases and Salts",
            "Organic Chemistry",
            "Electrochemistry",
            "Thermochemistry",
        ],
    },
    {
        "name": "English",
        "description": "English language skills for university entrance",
        "topics": [
            "Reading Comprehension",
            "Grammar and Sentence Structure",
            "Vocabulary and Word Usage",
            "Writing Skills",
            "Listening and Communication",
        ],
    },
]


async def seed() -> None:
    async with get_db_session() as session:
        created_subjects = 0
        created_topics = 0

        for subj_data in SUBJECTS_AND_TOPICS:
            # Check if subject already exists
            from sqlalchemy import select
            result = await session.execute(
                select(Subject).where(Subject.name == subj_data["name"])
            )
            subject = result.scalar_one_or_none()

            if subject is None:
                subject = Subject(
                    name=subj_data["name"],
                    description=subj_data["description"],
                    is_active=True,
                )
                session.add(subject)
                await session.flush()   # get subject.id
                created_subjects += 1
                logger.info("subject_created", name=subject.name, id=subject.id)
            else:
                logger.info("subject_exists", name=subject.name, id=subject.id)

            # Seed topics for this subject
            for topic_name in subj_data["topics"]:
                result = await session.execute(
                    select(Topic).where(
                        Topic.subject_id == subject.id,
                        Topic.name == topic_name,
                    )
                )
                existing_topic = result.scalar_one_or_none()

                if existing_topic is None:
                    topic = Topic(
                        subject_id=subject.id,
                        name=topic_name,
                        is_active=True,
                    )
                    session.add(topic)
                    created_topics += 1

        await session.flush()
        logger.info(
            "seed_complete",
            subjects_created=created_subjects,
            topics_created=created_topics,
        )
        print(f"\n✅ Seeding complete!")
        print(f"   Subjects created: {created_subjects}")
        print(f"   Topics created:   {created_topics}")


if __name__ == "__main__":
    asyncio.run(seed())
