"""
Seed additional questions for Physics, Chemistry, and English.
Run: python scripts/seed_more_questions.py
"""

import asyncio, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from app.database.connection import get_db_session
from app.repositories.question_repository import QuestionRepository
from app.repositories.subject_repository import SubjectRepository
from app.models.question import Question
from app.core.logging import setup_logging
setup_logging()

PHYSICS_QUESTIONS = [
    # easy
    ("What is the SI unit of force?", "Joule", "Newton", "Watt", "Pascal", "B", "easy",
     "The Newton (N) is the SI unit of force. 1 N = 1 kg·m/s². Named after Isaac Newton."),
    ("What is the speed of light in a vacuum?", "3×10⁶ m/s", "3×10⁸ m/s", "3×10¹⁰ m/s", "3×10⁴ m/s", "B", "easy",
     "The speed of light in a vacuum is approximately 3×10⁸ m/s (300,000 km/s). It is denoted by 'c'."),
    ("Which law states that every action has an equal and opposite reaction?", "Newton's First Law", "Newton's Second Law", "Newton's Third Law", "Law of Gravitation", "C", "easy",
     "Newton's Third Law: For every action force, there is an equal and opposite reaction force. Example: a rocket pushes gas down, gas pushes rocket up."),
    ("What type of energy does a moving object possess?", "Potential energy", "Chemical energy", "Kinetic energy", "Nuclear energy", "C", "easy",
     "Kinetic energy is the energy of motion. KE = ½mv². Any moving object has kinetic energy proportional to its mass and the square of its velocity."),
    ("What is the unit of electrical resistance?", "Ampere", "Volt", "Ohm", "Watt", "C", "easy",
     "The Ohm (Ω) is the SI unit of electrical resistance. Defined by Ohm's Law: R = V/I."),
    # medium
    ("A car accelerates from 0 to 20 m/s in 4 seconds. What is its acceleration?", "4 m/s²", "5 m/s²", "80 m/s²", "2 m/s²", "B", "medium",
     "Acceleration = Δv/Δt = (20-0)/4 = 5 m/s². This is the rate of change of velocity."),
    ("What is the work done when a 10 N force moves an object 5 m in the direction of the force?", "2 J", "15 J", "50 J", "0.5 J", "C", "medium",
     "Work = Force × Distance = 10 N × 5 m = 50 J. Work is only done when force has a component in the direction of motion."),
    ("Which type of wave requires a medium to travel?", "Light wave", "Radio wave", "Sound wave", "X-ray", "C", "medium",
     "Sound is a mechanical wave that requires a medium (solid, liquid, or gas). Electromagnetic waves like light travel through vacuum."),
    ("What happens to the pressure of a gas when its volume is halved at constant temperature?", "Halved", "Doubled", "Unchanged", "Quadrupled", "B", "medium",
     "Boyle's Law: P₁V₁ = P₂V₂ at constant temperature. If V halves, P doubles to keep the product constant."),
    ("A 60 W bulb is used for 2 hours. How much energy does it consume?", "120 J", "432,000 J", "30 J", "720 J", "B", "medium",
     "Energy = Power × Time = 60 W × (2×3600 s) = 60 × 7200 = 432,000 J = 432 kJ."),
    # hard
    ("What is the magnitude of the gravitational force between two 1 kg masses separated by 1 m? (G = 6.67×10⁻¹¹ N·m²/kg²)", "6.67×10⁻¹¹ N", "6.67×10⁻⁹ N", "9.8 N", "1 N", "A", "hard",
     "F = Gm₁m₂/r² = (6.67×10⁻¹¹ × 1 × 1) / 1² = 6.67×10⁻¹¹ N. This shows gravity is extremely weak between small masses."),
    ("An object is thrown horizontally from a cliff. Which component of velocity changes during flight (ignoring air resistance)?", "Horizontal only", "Both horizontal and vertical", "Vertical only", "Neither", "C", "hard",
     "Gravity acts downward, increasing vertical velocity. Horizontal velocity remains constant (no horizontal force). This is projectile motion."),
    ("In a series circuit with resistors 4Ω and 6Ω connected to a 20V battery, what is the current?", "5 A", "2 A", "3.3 A", "10 A", "B", "hard",
     "Total resistance = 4 + 6 = 10Ω. Current = V/R = 20/10 = 2 A. In series circuits, resistances add up."),
]

CHEMISTRY_QUESTIONS = [
    # easy
    ("What is the atomic number of Carbon?", "6", "12", "14", "8", "A", "easy",
     "Carbon has atomic number 6, meaning it has 6 protons in its nucleus. Its atomic mass is approximately 12 g/mol."),
    ("Which gas is produced when acids react with metals?", "Oxygen", "Carbon dioxide", "Hydrogen", "Nitrogen", "C", "easy",
     "When acids react with metals: Metal + Acid → Salt + Hydrogen gas. Example: Zn + H₂SO₄ → ZnSO₄ + H₂↑"),
    ("What is the pH of pure water at 25°C?", "0", "7", "14", "5", "B", "easy",
     "Pure water has a pH of 7, making it neutral. pH < 7 is acidic, pH > 7 is basic/alkaline."),
    ("What type of bond is formed when electrons are shared between atoms?", "Ionic bond", "Metallic bond", "Covalent bond", "Hydrogen bond", "C", "easy",
     "Covalent bonds form when atoms share electrons. Example: H₂O — oxygen shares electrons with two hydrogen atoms."),
    ("What is the chemical formula for water?", "HO", "H₂O", "H₂O₂", "OH", "B", "easy",
     "Water is H₂O — two hydrogen atoms bonded to one oxygen atom. H₂O₂ is hydrogen peroxide, a different compound."),
    # medium
    ("How many moles of NaCl are in 58.5 g? (Molar mass of NaCl = 58.5 g/mol)", "0.5", "1", "2", "58.5", "B", "medium",
     "Moles = mass/molar mass = 58.5/58.5 = 1 mol. The molar mass of NaCl = 23 (Na) + 35.5 (Cl) = 58.5 g/mol."),
    ("What is the oxidation state of oxygen in H₂O₂?", "-2", "-1", "0", "+2", "B", "medium",
     "In H₂O₂, hydrogen is +1. For the molecule to be neutral: 2(+1) + 2(O) = 0, so O = -1. This differs from water where O = -2."),
    ("Which type of reaction involves a substance combining with oxygen?", "Decomposition", "Combustion", "Displacement", "Neutralisation", "B", "medium",
     "Combustion is a reaction where a substance reacts rapidly with oxygen, producing heat and light. Example: CH₄ + 2O₂ → CO₂ + 2H₂O"),
    ("What is the product when NaOH reacts with HCl?", "Na₂O + H₂", "NaCl + H₂O", "Na + ClOH", "NaH + ClO", "B", "medium",
     "NaOH + HCl → NaCl + H₂O. This is a neutralisation reaction — acid + base → salt + water."),
    ("In electrolysis of water, which gas is produced at the cathode?", "Oxygen", "Hydrogen", "Chlorine", "Nitrogen", "B", "medium",
     "At the cathode (negative electrode): 2H⁺ + 2e⁻ → H₂. At the anode: 4OH⁻ → O₂ + 2H₂O + 4e⁻. Hydrogen is produced at twice the volume of oxygen."),
    # hard
    ("What is the concentration of a solution made by dissolving 4 g of NaOH in 500 mL of water? (Molar mass NaOH = 40 g/mol)", "0.1 M", "0.2 M", "0.4 M", "0.8 M", "B", "hard",
     "Moles of NaOH = 4/40 = 0.1 mol. Volume = 0.5 L. Concentration = moles/volume = 0.1/0.5 = 0.2 mol/L (0.2 M)."),
    ("Which quantum number describes the shape of an orbital?", "Principal (n)", "Azimuthal (l)", "Magnetic (mₗ)", "Spin (mₛ)", "B", "hard",
     "The azimuthal (angular momentum) quantum number 'l' defines orbital shape: l=0 is s, l=1 is p, l=2 is d, l=3 is f."),
    ("What is the hybridisation of carbon in methane (CH₄)?", "sp", "sp²", "sp³", "sp³d", "C", "hard",
     "In CH₄, carbon forms 4 σ-bonds. This requires sp³ hybridisation — mixing one s and three p orbitals to create 4 equivalent orbitals arranged tetrahedrally at 109.5°."),
]

ENGLISH_QUESTIONS = [
    # easy
    ("Which sentence is grammatically correct?", "She don't know the answer.", "She doesn't knows the answer.", "She doesn't know the answer.", "She not know the answer.", "C", "easy",
     "'She doesn't know' is correct. With third-person singular subjects (he/she/it), use 'doesn't' + base verb. Never 'doesn't knows'."),
    ("What is the plural of 'child'?", "Childs", "Childes", "Children", "Childrens", "C", "easy",
     "'Children' is the irregular plural of 'child'. It doesn't follow the standard -s rule. Other irregulars: man→men, mouse→mice."),
    ("Which word is a synonym for 'happy'?", "Sad", "Angry", "Joyful", "Tired", "C", "easy",
     "Synonyms have similar meanings. 'Joyful' means feeling great happiness — the same as 'happy'. The others are antonyms or unrelated."),
    ("What is the past tense of 'go'?", "Goed", "Gone", "Goes", "Went", "D", "easy",
     "'Went' is the simple past tense of 'go'. It is an irregular verb. 'Gone' is the past participle used with auxiliary verbs: 'has gone'."),
    ("Choose the correct preposition: 'She arrived ___ the airport.'", "in", "on", "at", "to", "C", "easy",
     "Use 'at' for specific locations/points: at the airport, at the station, at the door. 'In' is for enclosed spaces; 'on' is for surfaces."),
    # medium
    ("Which of the following is a compound sentence?", "She ran fast.", "Although she was tired, she finished.", "She ran and he walked.", "Running fast is tiring.", "C", "medium",
     "A compound sentence joins two independent clauses with a coordinating conjunction (FANBOYS). 'She ran AND he walked' — two independent clauses joined by 'and'."),
    ("What does the word 'ambiguous' mean?", "Clear and obvious", "Open to more than one interpretation", "Completely wrong", "Very important", "B", "medium",
     "'Ambiguous' means having more than one possible meaning or interpretation. Example: 'I saw the man with the telescope' — who had the telescope?"),
    ("Identify the passive voice sentence:", "The dog chased the cat.", "The students completed the assignment.", "The letter was written by John.", "She reads books every day.", "C", "medium",
     "Passive voice: subject receives the action. 'The letter WAS WRITTEN by John' — 'letter' is the subject but receives the action. Active: John wrote the letter."),
    ("Which literary device is used in 'The wind whispered through the trees'?", "Simile", "Metaphor", "Personification", "Alliteration", "C", "medium",
     "Personification gives human qualities to non-human things. Wind cannot whisper — this is a human action. Simile uses 'like/as'; metaphor directly equates two things."),
    ("Choose the correct word: 'The team ___ their best.'", "done", "did", "do", "doing", "B", "medium",
     "'Did' is the simple past tense of 'do', used for completed actions. 'Done' is the past participle (needs an auxiliary: 'has done'). The sentence is in simple past."),
    # hard
    ("In the sentence 'Having finished the exam, the students left the hall,' what is 'Having finished the exam'?", "Relative clause", "Participle phrase", "Noun clause", "Adverbial clause", "B", "medium",
     "A participle phrase begins with a present or past participle. 'Having finished' is a perfect participle phrase modifying 'students'. It implies the action happened before leaving."),
    ("Which sentence correctly uses a semicolon?", "I like coffee; but I prefer tea.", "I like coffee; I prefer tea.", "I like; coffee and tea.", "I; like coffee.", "B", "hard",
     "Semicolons join two independent clauses without a conjunction. 'I like coffee; I prefer tea' — both sides are complete sentences. Never use a semicolon before 'but' or 'and'."),
    ("What is the meaning of the prefix 'mis-' in 'misunderstand'?", "Again", "Before", "Wrongly", "Against", "C", "hard",
     "The prefix 'mis-' means wrongly or badly. Misunderstand = understand wrongly. Other examples: misspell, mislead, misjudge."),
]


async def seed():
    async with get_db_session() as session:
        subject_repo = SubjectRepository(session)
        question_repo = QuestionRepository(session)
        total = 0

        for subj_name, questions in [
            ("Physics", PHYSICS_QUESTIONS),
            ("Chemistry", CHEMISTRY_QUESTIONS),
            ("English", ENGLISH_QUESTIONS),
        ]:
            subject = await subject_repo.get_by_name(subj_name)
            if not subject:
                print(f"⚠️  Subject '{subj_name}' not found")
                continue

            for q in questions:
                q_text, a, b, c, d, correct, difficulty, explanation = q
                exists = await session.execute(
                    select(Question).where(
                        Question.subject_id == subject.id,
                        Question.question_text == q_text,
                    )
                )
                if exists.scalar_one_or_none():
                    continue
                await question_repo.create(
                    subject_id=subject.id,
                    question_text=q_text,
                    option_a=a, option_b=b, option_c=c, option_d=d,
                    correct_option=correct,
                    difficulty=difficulty,
                    explanation=explanation,
                    source="EUEE Practice",
                    is_verified=True,
                )
                total += 1

        print(f"\n✅ Done! Questions added: {total}")

if __name__ == "__main__":
    asyncio.run(seed())
