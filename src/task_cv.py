# src/task_cv.py

from crewai import Task
from .agent_cv import cv_agent, match_agent

# ---------- Tâche 1 : donner la spécialité du CV ----------
def create_cv_task(cv_text: str) -> Task:
    return Task(
        description=(
            "Analyse ce CV :\n\n"
            f"{cv_text}\n\n"
            "Objectif : Donne UNE seule spécialité principale du candidat.\n"
            "Tu dois répondre UNIQUEMENT au format JSON valide :\n"
            "{\n"
            '  \"specialite\": \"...\",\n'
            '  \"justification\": \"...\" \n'
            "}\n"
            "Pas de texte avant ni après le JSON."
        ),
        expected_output="Un JSON avec la spécialité et une justification.",
        agent=cv_agent,
    )

# ---------- Tâche 2 : scoring CV - Offre ----------
def create_matching_task(cv_text: str, job_offer_text: str) -> Task:
    return Task(
        description=(
            "On te donne un CV et une offre d’emploi.\n\n"
            "CV :\n"
            f"{cv_text}\n\n"
            "Offre d'emploi :\n"
            f"{job_offer_text}\n\n"
            "Objectif : Évalue l’adéquation entre ce CV et cette offre d’emploi.\n"
            "Donne un score de matching entre 0 et 100, puis une justification.\n"
            "Réponds UNIQUEMENT au format JSON valide :\n"
            "{\n"
            '  \"score\": 85,\n'
            '  \"justification\": \"...\" \n'
            "}\n"
            "Pas de texte avant ni après le JSON."
        ),
        expected_output="Un JSON avec un score entre 0 et 100 et une justification.",
        agent=match_agent,
    )
