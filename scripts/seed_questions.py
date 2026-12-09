"""
Seed verified practice questions into the database.

Run after seed_subjects.py:
    python scripts/seed_questions.py

Safe to run multiple times — skips questions that already exist
by checking for identical question_text + subject_id combinations.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database.connection import get_db_session
from app.repositories.question_repository import QuestionRepository
from app.repositories.subject_repository import SubjectRepository
from app.core.logging import setup_logging, get_logger
from sqlalchemy import select
from app.models.question import Question

setup_logging()
logger = get_logger(__name__)

# ── Question bank ──────────────────────────────────────────────────────────────
# Format: (question_text, option_a, option_b, option_c, option_d, correct, difficulty, explanation)

BIOLOGY_QUESTIONS = [
    # ── EASY ──────────────────────────────────────────────────────────────────
    (
        "Which organelle is known as the powerhouse of the cell?",
        "Nucleus", "Ribosome", "Mitochondria", "Golgi apparatus",
        "C", "easy",
        "The mitochondria produces ATP through cellular respiration, supplying energy to the cell. "
        "This is why it is called the powerhouse of the cell."
    ),
    (
        "What is the basic unit of life?",
        "Tissue", "Organ", "Cell", "Organism",
        "C", "easy",
        "The cell is the smallest structural and functional unit of all living organisms. "
        "All living things are made of one or more cells."
    ),
    (
        "Which molecule carries genetic information in most living organisms?",
        "RNA", "ATP", "DNA", "Protein",
        "C", "easy",
        "DNA (deoxyribonucleic acid) stores genetic information. It contains instructions "
        "for growth, development, functioning, and reproduction of all known organisms."
    ),
    (
        "What process do plants use to make their own food?",
        "Respiration", "Photosynthesis", "Fermentation", "Digestion",
        "B", "easy",
        "Photosynthesis uses sunlight, water, and carbon dioxide to produce glucose and oxygen. "
        "This occurs in chloroplasts, which contain the green pigment chlorophyll."
    ),
    (
        "Which blood cells are responsible for fighting infections?",
        "Red blood cells", "Platelets", "White blood cells", "Plasma cells",
        "C", "easy",
        "White blood cells (leukocytes) are part of the immune system. They identify and destroy "
        "pathogens like bacteria and viruses."
    ),
    (
        "What is the function of the nucleus in a cell?",
        "Energy production", "Protein synthesis", "Control centre and DNA storage", "Waste removal",
        "C", "easy",
        "The nucleus acts as the control centre of the cell. It contains DNA and directs "
        "cellular activities including growth, metabolism, and reproduction."
    ),
    (
        "Which organ pumps blood throughout the body?",
        "Lungs", "Liver", "Kidney", "Heart",
        "D", "easy",
        "The heart is a muscular organ that pumps blood through the circulatory system. "
        "It beats approximately 60-100 times per minute in a healthy adult."
    ),
    (
        "What gas do plants absorb from the atmosphere during photosynthesis?",
        "Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen",
        "C", "easy",
        "Plants absorb carbon dioxide (CO₂) from the atmosphere through tiny pores called stomata. "
        "CO₂ is combined with water using light energy to produce glucose."
    ),
    (
        "What is the site of protein synthesis in a cell?",
        "Mitochondria", "Ribosome", "Lysosome", "Vacuole",
        "B", "easy",
        "Ribosomes are small organelles found in all cells. They read mRNA instructions and "
        "assemble amino acids into proteins — a process called translation."
    ),
    (
        "Which part of the plant conducts photosynthesis?",
        "Root", "Stem", "Leaf", "Flower",
        "C", "easy",
        "Leaves contain chloroplasts with chlorophyll, which absorbs sunlight. "
        "The large flat surface area of leaves maximises light absorption for photosynthesis."
    ),

    # ── MEDIUM ────────────────────────────────────────────────────────────────
    (
        "Which organelle is primarily responsible for ATP production through cellular respiration?",
        "Nucleus", "Ribosome", "Mitochondria", "Golgi apparatus",
        "C", "medium",
        "Mitochondria perform cellular respiration, converting glucose and oxygen into ATP. "
        "The inner membrane (cristae) contains the electron transport chain which generates most ATP."
    ),
    (
        "What is the term for the movement of water across a semipermeable membrane from low solute to high solute concentration?",
        "Diffusion", "Active transport", "Osmosis", "Facilitated diffusion",
        "C", "medium",
        "Osmosis is the passive movement of water molecules across a semipermeable membrane "
        "from a region of lower solute concentration to higher solute concentration."
    ),
    (
        "During which phase of mitosis do chromosomes line up at the cell equator?",
        "Prophase", "Metaphase", "Anaphase", "Telophase",
        "B", "medium",
        "During metaphase, chromosomes are pulled to the middle of the cell (metaphase plate) "
        "by spindle fibers. This alignment ensures equal distribution to daughter cells."
    ),
    (
        "What is the role of the Golgi apparatus?",
        "Energy production", "DNA replication", "Processing and packaging proteins", "Cell division",
        "C", "medium",
        "The Golgi apparatus modifies, packages, and ships proteins and lipids to their "
        "destinations inside or outside the cell. It acts like the cell's post office."
    ),
    (
        "Which type of RNA carries amino acids to the ribosome during translation?",
        "mRNA", "rRNA", "tRNA", "snRNA",
        "C", "medium",
        "Transfer RNA (tRNA) carries specific amino acids to the ribosome. Each tRNA has an "
        "anticodon that matches a codon on mRNA, ensuring the correct amino acid is added."
    ),
    (
        "What is the difference between mitosis and meiosis?",
        "Mitosis produces 4 cells; meiosis produces 2",
        "Mitosis produces genetically identical cells; meiosis produces genetically diverse cells",
        "Mitosis occurs only in sex cells; meiosis occurs in all cells",
        "Mitosis reduces chromosome number; meiosis maintains it",
        "B", "medium",
        "Mitosis produces 2 identical diploid daughter cells for growth and repair. "
        "Meiosis produces 4 genetically unique haploid cells for sexual reproduction."
    ),
    (
        "What is the function of stomata in plant leaves?",
        "Absorb sunlight", "Exchange gases and regulate water loss", "Absorb water from soil", "Produce chlorophyll",
        "B", "medium",
        "Stomata are pores in the leaf surface that allow CO₂ to enter for photosynthesis "
        "and O₂ to exit. Guard cells control their opening and closing to regulate water loss."
    ),
    (
        "Which blood type is considered the universal donor?",
        "AB positive", "O negative", "A positive", "B negative",
        "B", "medium",
        "O negative blood lacks A, B, and Rh antigens on red blood cells, so it can be given "
        "to patients of any blood type without triggering an immune reaction."
    ),
    (
        "What is the function of the cell membrane?",
        "Energy storage", "Protein production", "Controls what enters and exits the cell", "DNA storage",
        "C", "medium",
        "The cell membrane (plasma membrane) is selectively permeable — it controls the passage "
        "of substances. It maintains the internal environment using lipid bilayer and proteins."
    ),
    (
        "In Mendel's law of segregation, what happens to alleles during gamete formation?",
        "They blend together", "They separate so each gamete gets one allele", "They duplicate", "They are destroyed",
        "B", "medium",
        "Mendel's Law of Segregation states that the two alleles for a trait separate during "
        "meiosis so that each gamete (egg or sperm) receives only one allele."
    ),
    (
        "What is the product of anaerobic respiration in animal cells?",
        "Ethanol and CO₂", "Glucose and oxygen", "Lactic acid", "Water and ATP only",
        "C", "medium",
        "In animal cells without oxygen, glucose is converted to lactic acid through "
        "anaerobic respiration (lactic acid fermentation), producing a small amount of ATP."
    ),
    (
        "Which part of the brain controls balance and coordination?",
        "Cerebrum", "Medulla oblongata", "Cerebellum", "Hypothalamus",
        "C", "medium",
        "The cerebellum coordinates voluntary movements, balance, and fine motor skills. "
        "Damage to the cerebellum causes uncoordinated movement (ataxia)."
    ),
    (
        "What is the term for organisms that can produce their own food from sunlight?",
        "Heterotrophs", "Decomposers", "Autotrophs", "Carnivores",
        "C", "medium",
        "Autotrophs (producers) make their own organic food from inorganic sources using energy "
        "(photosynthesis uses sunlight; chemosynthesis uses chemical energy)."
    ),
    (
        "Which enzyme breaks down hydrogen peroxide in cells?",
        "Amylase", "Catalase", "Lipase", "Protease",
        "B", "medium",
        "Catalase is an enzyme found in peroxisomes that rapidly breaks down hydrogen peroxide "
        "(H₂O₂) into water and oxygen, preventing cellular damage."
    ),
    (
        "What is the genotype of an individual who is homozygous dominant for a trait?",
        "Aa", "aa", "AA", "aA",
        "C", "medium",
        "Homozygous dominant means both alleles are the dominant form, written as 'AA'. "
        "These individuals always express the dominant phenotype and pass 'A' to all offspring."
    ),

    # ── HARD ──────────────────────────────────────────────────────────────────
    (
        "During the electron transport chain, what is the final electron acceptor?",
        "Carbon dioxide", "NAD+", "Oxygen", "ATP",
        "C", "hard",
        "Oxygen is the final electron acceptor in the electron transport chain. It combines with "
        "electrons and hydrogen ions to form water (H₂O). Without oxygen, the chain stops."
    ),
    (
        "Which mutation type involves the insertion of one nucleotide, causing a shift in the reading frame?",
        "Substitution", "Frameshift insertion", "Silent mutation", "Missense mutation",
        "B", "hard",
        "A frameshift insertion adds one or more nucleotides, shifting the reading frame of all "
        "downstream codons. This typically produces a non-functional protein."
    ),
    (
        "What is the role of helicase during DNA replication?",
        "Adds new nucleotides", "Unwinds the double helix", "Joins Okazaki fragments", "Proofreads DNA",
        "B", "hard",
        "Helicase breaks the hydrogen bonds between complementary base pairs, unwinding and "
        "separating the two DNA strands at the replication fork to allow copying."
    ),
    (
        "In the lac operon of E. coli, what happens when lactose is absent?",
        "RNA polymerase binds the promoter freely",
        "The repressor binds the operator, blocking transcription",
        "The structural genes are transcribed continuously",
        "Allolactose binds the repressor",
        "B", "hard",
        "Without lactose, the repressor protein binds to the operator region of the lac operon, "
        "preventing RNA polymerase from transcribing the structural genes (lacZ, lacY, lacA)."
    ),
    (
        "Which process describes the movement of CO₂ from body tissues to red blood cells?",
        "Active transport", "Diffusion down a concentration gradient", "Osmosis", "Endocytosis",
        "B", "hard",
        "CO₂ produced by respiring tissues diffuses into the blood along its concentration gradient. "
        "About 70% is converted to bicarbonate ions; some binds to haemoglobin."
    ),
    (
        "What is the significance of the semiconservative model of DNA replication?",
        "Each new DNA molecule has two new strands",
        "Each new DNA molecule contains one original and one new strand",
        "The original DNA is completely degraded",
        "Only one strand of DNA is replicated",
        "B", "hard",
        "In semiconservative replication (confirmed by Meselson-Stahl), each daughter DNA molecule "
        "retains one parental strand and one newly synthesised strand."
    ),
    (
        "Which enzyme is responsible for joining Okazaki fragments on the lagging strand during DNA replication?",
        "Helicase", "DNA polymerase III", "DNA ligase", "Primase",
        "C", "hard",
        "DNA ligase seals the nicks between Okazaki fragments by forming phosphodiester bonds, "
        "creating a continuous lagging strand. It is essential for completing replication."
    ),
    (
        "What is Hardy-Weinberg equilibrium used to describe?",
        "Rate of natural selection",
        "Allele frequencies in a non-evolving population",
        "Speed of genetic drift",
        "Mutation rate in diploid organisms",
        "B", "hard",
        "Hardy-Weinberg equilibrium describes allele and genotype frequencies that remain constant "
        "in a population without evolution (no mutation, migration, selection, or genetic drift)."
    ),
    (
        "During meiosis, crossing over (recombination) occurs between non-sister chromatids at which stage?",
        "Metaphase I", "Anaphase II", "Prophase I", "Telophase II",
        "C", "hard",
        "Crossing over occurs during prophase I when homologous chromosomes pair up (synapsis) "
        "and exchange segments at points called chiasmata, increasing genetic variation."
    ),
    (
        "What type of feedback mechanism regulates blood glucose levels by insulin and glucagon?",
        "Positive feedback", "Negative feedback", "Feed-forward regulation", "Cascade amplification",
        "B", "hard",
        "Blood glucose is regulated by negative feedback. High glucose triggers insulin release "
        "(lowers glucose); low glucose triggers glucagon release (raises glucose). "
        "Each response counteracts the original change."
    ),
    (
        "Which enzyme removes the RNA primer during DNA replication in prokaryotes?",
        "DNA polymerase I", "DNA polymerase III", "DNA ligase", "Topoisomerase",
        "A", "hard",
        "In prokaryotes, DNA polymerase I has 5'→3' exonuclease activity that removes RNA primers "
        "and replaces them with DNA nucleotides. DNA ligase then seals the remaining nick."
    ),
]

MATHEMATICS_QUESTIONS = [
    (
        "What is the value of sin(90°)?",
        "0", "1", "-1", "0.5",
        "B", "easy",
        "sin(90°) = 1. This is a fundamental trigonometric value. At 90°, the y-coordinate "
        "on the unit circle is 1, so sin(90°) = 1."
    ),
    (
        "What is the derivative of f(x) = x²?",
        "x", "2x", "x²", "2",
        "B", "easy",
        "Using the power rule: d/dx(xⁿ) = nxⁿ⁻¹. For x², n=2, so the derivative is 2x¹ = 2x."
    ),
    (
        "What is the slope of a horizontal line?",
        "1", "Undefined", "0", "-1",
        "C", "easy",
        "A horizontal line has no vertical change (rise = 0) over any horizontal distance (run). "
        "Slope = rise/run = 0/run = 0."
    ),
    (
        "Solve for x: 2x + 6 = 14",
        "x = 3", "x = 4", "x = 10", "x = 7",
        "B", "easy",
        "2x + 6 = 14 → 2x = 14 - 6 → 2x = 8 → x = 4."
    ),
    (
        "What is the area of a circle with radius 5?",
        "10π", "25π", "5π", "50π",
        "B", "easy",
        "Area of a circle = πr². With r = 5: Area = π(5²) = 25π."
    ),
    (
        "If log₂(8) = x, what is x?",
        "2", "4", "3", "8",
        "C", "medium",
        "log₂(8) asks: 2 to what power equals 8? Since 2³ = 8, x = 3."
    ),
    (
        "What is the integral of f(x) = 3x²?",
        "6x", "x³", "x³ + C", "3x³ + C",
        "C", "medium",
        "∫3x² dx = 3·(x³/3) + C = x³ + C. Using the power rule for integration: ∫xⁿ dx = xⁿ⁺¹/(n+1) + C."
    ),
    (
        "What are the roots of x² - 5x + 6 = 0?",
        "x = 1 and x = 6", "x = 2 and x = 3", "x = -2 and x = -3", "x = 2 and x = -3",
        "B", "medium",
        "Factor: (x-2)(x-3) = 0, so x = 2 or x = 3. "
        "Verify: 2² - 5(2) + 6 = 4-10+6 = 0 ✓ and 3² - 5(3) + 6 = 9-15+6 = 0 ✓"
    ),
]


async def seed() -> None:
    async with get_db_session() as session:
        subject_repo = SubjectRepository(session)
        question_repo = QuestionRepository(session)

        total_added = 0

        # Seed Biology questions
        biology = await subject_repo.get_by_name("Biology")
        if biology:
            for q_data in BIOLOGY_QUESTIONS:
                q_text, a, b, c, d, correct, difficulty, explanation = q_data

                # Skip if already exists
                existing = await session.execute(
                    select(Question).where(
                        Question.subject_id == biology.id,
                        Question.question_text == q_text,
                    )
                )
                if existing.scalar_one_or_none():
                    continue

                await question_repo.create(
                    subject_id=biology.id,
                    question_text=q_text,
                    option_a=a, option_b=b, option_c=c, option_d=d,
                    correct_option=correct,
                    difficulty=difficulty,
                    explanation=explanation,
                    source="EUEE Practice",
                    is_verified=True,
                )
                total_added += 1

        # Seed Mathematics questions
        math = await subject_repo.get_by_name("Mathematics")
        if math:
            for q_data in MATHEMATICS_QUESTIONS:
                q_text, a, b, c, d, correct, difficulty, explanation = q_data

                existing = await session.execute(
                    select(Question).where(
                        Question.subject_id == math.id,
                        Question.question_text == q_text,
                    )
                )
                if existing.scalar_one_or_none():
                    continue

                await question_repo.create(
                    subject_id=math.id,
                    question_text=q_text,
                    option_a=a, option_b=b, option_c=c, option_d=d,
                    correct_option=correct,
                    difficulty=difficulty,
                    explanation=explanation,
                    source="EUEE Practice",
                    is_verified=True,
                )
                total_added += 1

        await session.flush()
        print(f"\n✅ Seeding complete! Questions added: {total_added}")


if __name__ == "__main__":
    asyncio.run(seed())
