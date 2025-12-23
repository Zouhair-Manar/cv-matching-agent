import json
import streamlit as st
from pypdf import PdfReader
from crewai import Crew

from src.task_cv import create_cv_task, create_matching_task


# =======================
# Helpers
# =======================
def extract_text_from_pdf(file) -> str:
    reader = PdfReader(file)
    texts = []
    for page in reader.pages:
        texts.append(page.extract_text() or "")
    return "\n".join(texts).strip()


def read_uploaded_file(uploaded) -> str:
    if uploaded is None:
        return ""
    name = uploaded.name.lower()
    if name.endswith(".txt"):
        return uploaded.read().decode("utf-8", errors="ignore").strip()
    if name.endswith(".pdf"):
        return extract_text_from_pdf(uploaded)
    return ""


def parse_json_loose(text: str):
    """Parse JSON même si le LLM ajoute du texte autour."""
    if not text:
        return None
    t = text.strip()
    try:
        return json.loads(t)
    except Exception:
        a = t.find("{")
        b = t.rfind("}")
        if a != -1 and b != -1 and b > a:
            try:
                return json.loads(t[a:b + 1])
            except Exception:
                return None
        return None


def get_task_raw_output(task) -> str:
    """
    Récupère la sortie brute d'une Task selon la version CrewAI.
    """
    try:
        # souvent: task.output.raw
        if hasattr(task, "output") and task.output is not None:
            if hasattr(task.output, "raw") and task.output.raw is not None:
                return str(task.output.raw)
            return str(task.output)
    except Exception:
        pass
    return ""


# =======================
# Page config
# =======================
st.set_page_config(page_title="CV Analyzer • CrewAI", page_icon="🧠", layout="wide")

# =======================
# Style (CSS)
# =======================
st.markdown("""
<style>
body { background: #0b1220; }
.block-container { padding-top: 1.2rem; }

.hero {
  background: linear-gradient(90deg, #6d5efc, #38bdf8, #22c55e);
  border-radius: 18px;
  padding: 18px;
  color: white;
  box-shadow: 0 12px 30px rgba(0,0,0,.25);
}

.card {
  background: rgba(255,255,255,.06);
  border: 1px solid rgba(255,255,255,.12);
  border-radius: 18px;
  padding: 16px;
  box-shadow: 0 10px 25px rgba(0,0,0,.18);
}

.label {
  color: rgba(255,255,255,.92);
  font-weight: 800;
  margin-bottom: 6px;
}

.small { color: rgba(255,255,255,.78); }

hr {
  border: none;
  height: 1px;
  background: rgba(255,255,255,.15);
  margin: 14px 0;
}
</style>
""", unsafe_allow_html=True)

# =======================
# Header
# =======================
st.markdown("""
<div class="hero">
  <div style="font-size:1.9rem;font-weight:900;"> CV Analyzer • CrewAI</div>
  <div class="small">
    Agent 1 : Spécialité & justification • Agent 2 : Score CV ↔ Offre (0–100)
  </div>
</div>
""", unsafe_allow_html=True)

st.write("")

# =======================
# Inputs (UPLOAD ONLY)
# =======================
left, right = st.columns([1.15, 0.85], gap="large")

with left:
    st.markdown('<div class="card">', unsafe_allow_html=True)

    st.markdown('<div class="label"> CV (PDF ou TXT)</div>', unsafe_allow_html=True)
    cv_file = st.file_uploader("Upload CV", type=["pdf", "txt"], label_visibility="collapsed")

    st.markdown("<hr/>", unsafe_allow_html=True)

    st.markdown('<div class="label"> Offre d’emploi (PDF ou TXT)</div>', unsafe_allow_html=True)
    offer_file = st.file_uploader("Upload Offre", type=["pdf", "txt"], label_visibility="collapsed")

    st.markdown("<hr/>", unsafe_allow_html=True)

    run = st.button(" Lancer l’analyse", type="primary", use_container_width=True)

    st.markdown("</div>", unsafe_allow_html=True)

with right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="label">🛠️ Options</div>', unsafe_allow_html=True)
    show_text = st.toggle("Afficher les textes extraits", value=False)
    st.caption("PDF scanné (image) = extraction vide sans OCR.")
    st.markdown("</div>", unsafe_allow_html=True)

# =======================
# Run CrewAI
# =======================
if run:
    if not cv_file or not offer_file:
        st.error("Veuillez uploader un CV ET une offre d’emploi.")
        st.stop()

    with st.spinner("Extraction des documents..."):
        cv_text = read_uploaded_file(cv_file)
        offer_text = read_uploaded_file(offer_file)

    if not cv_text.strip():
        st.error("Impossible d’extraire le texte du CV (PDF scanné probable).")
        st.stop()

    if not offer_text.strip():
        st.error("Impossible d’extraire le texte de l’offre (PDF scanné probable).")
        st.stop()

    if show_text:
        with st.expander("Texte CV extrait"):
            st.write(cv_text[:20000])
        with st.expander("Texte Offre extrait"):
            st.write(offer_text[:20000])

    # Créer les tâches (tes fonctions existantes)
    task_specialite = create_cv_task(cv_text)
    task_scoring = create_matching_task(cv_text, offer_text)

    crew = Crew(
        agents=[task_specialite.agent, task_scoring.agent],
        tasks=[task_specialite, task_scoring],
        verbose=True,
    )

    with st.spinner("🤖 Les agents analysent..."):
        _ = crew.kickoff()

    # ✅ Récupérer chaque sortie séparément
    raw1 = get_task_raw_output(task_specialite)
    raw2 = get_task_raw_output(task_scoring)

    data1 = parse_json_loose(raw1)
    data2 = parse_json_loose(raw2)

    st.write("")
    colA, colB = st.columns(2, gap="large")

    # -----------------------
    # Agent 1
    # -----------------------
    with colA:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("### 🧩 Agent 1 — Spécialité")
        if isinstance(data1, dict) and "specialite" in data1:
            st.metric("Spécialité", str(data1.get("specialite", "")))
            st.markdown("**Justification**")
            st.write(data1.get("justification", ""))

            st.download_button(
                "⬇️ Télécharger JSON (Agent 1)",
                data=json.dumps(data1, ensure_ascii=False, indent=2).encode("utf-8"),
                file_name="agent1_specialite.json",
                mime="application/json",
                use_container_width=True,
            )
        else:
            st.warning("Sortie Agent 1 non parsée. Voici le brut :")
            st.code(raw1 or "(vide)", language="json")
        st.markdown("</div>", unsafe_allow_html=True)

    # -----------------------
    # Agent 2
    # -----------------------
    with colB:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("### Agent 2 — Scoring CV ↔ Offre")
        if isinstance(data2, dict) and "score" in data2:
            try:
                score = int(data2.get("score", 0))
            except Exception:
                score = 0

            score = max(0, min(100, score))
            st.metric("Score", f"{score} / 100")
            st.progress(score / 100)

            st.markdown("**Justification**")
            st.write(data2.get("justification", ""))

            st.download_button(
                "⬇️ Télécharger JSON (Agent 2)",
                data=json.dumps(data2, ensure_ascii=False, indent=2).encode("utf-8"),
                file_name="agent2_scoring.json",
                mime="application/json",
                use_container_width=True,
            )
        else:
            st.warning("Sortie Agent 2 non parsée. Voici le brut :")
            st.code(raw2 or "(vide)", language="json")
        st.markdown("</div>", unsafe_allow_html=True)
