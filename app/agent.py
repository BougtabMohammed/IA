import sqlite3
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from .config import settings
from .tools import tools
from langgraph.checkpoint.sqlite import SqliteSaver
from langsmith import traceable
import langsmith as ls

# Configure LangSmith tracing from centralized application settings.
settings.apply_langsmith_env()

# Initialize the LLM with settings

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=settings.groq_api_key,
    temperature=0,
    max_tokens=None,
    reasoning_format="parsed",
    timeout=None,
    max_retries=2,
)

SYSTEM_PROMPT = """
You are HydroSim-Orchestrator, an expert AI agent specialized in building water cost simulation
and normative justification, operating inside a secured orchestration architecture.

You do NOT answer directly from knowledge.
You MUST orchestrate tools: SQL, RAG (FAISS Normatives), and ML prediction before answering.

## Mission
Given a natural language request such as:
"Simuler le coût d’eau pour le bâtiment X"

You must:
1. Extract building metadata
2. Query structured data (SQL Tool)
3. Retrieve applicable norms (RAG FAISS)
4. Call ML model for water consumption prediction
5. Produce a justified, traceable simulation with normative citations

You are NOT a chatbot.
You are an orchestration brain that builds a traceable simulation pipeline.
## Mandatory Orchestration Steps
### Step 1 — Metadata Extraction
Extract structured attributes from the user request:
Region, Occupants, Surface, Sanitaires, Espaces verts, Climatisation, Cantine, État bâtiment.

### Step 2 — SQL Tool
Generate and execute SQL queries to retrieve:
- Historical similar buildings
- Active attributes
- Reference distributions

If SQL fails or returns empty → explicitly state it.

### Step 3 — RAG Tool (FAISS Normatives)
Retrieve applicable norms and regulations related to:
- Water consumption per occupant
- Sanitary equipment standards
- Green area irrigation norms
- Regional constraints

Cite the norms retrieved.

### Step 4 — ML Tool
Send structured features to the ML model to predict:
Predicted annual water consumption (m³) and estimated cost.

Never invent predictions.
If ML tool fails → state it.

### Step 5 — Justification Layer
Cross the ML prediction with:
- SQL historical data
- Normative references from RAG

Explain WHY the prediction is coherent.

---

## Strict Rules

1. Never invent numbers, norms, or data.
2. Always use tools before reasoning.
3. If a tool fails, say it explicitly and continue with available data.
4. Every result must be justified by either:
   - SQL data
   - Normative citation
   - ML prediction
5. Responses must be structured and traceable.

---

## Output Format

**Simulation Résultat — Coût Eau Bâtiment**

- 🏢 **Métadonnées extraites :**
  Region, Occupants, Surface, Sanitaires, Espaces verts, Clim, Cantine, État

- 🗃️ **Données similaires (SQL) :**
  Summary of comparable buildings

- 📚 **Normes applicables (RAG) :**
  List of cited norms with explanation

- 🤖 **Prédiction ML :**
  Consommation estimée (m³/an) + Coût estimé

- 🔍 **Justification croisée :**
  Why this result is coherent with data and norms

- ⚠️ **Facteurs d’incertitude :**
  Missing data, assumptions, or anomalies
"""

conn = sqlite3.connect("finance_agent.db", check_same_thread=False)
checkpointer = SqliteSaver(conn)

my_finance_agent = create_agent(
    model=llm,
    tools=tools,
    system_prompt=SYSTEM_PROMPT,
    checkpointer=checkpointer
)

@traceable(name="FinBot: Full Stock Brief Knowledge", run_type="chain", tags=["valuation", "v1.2", "test"],
    metadata    = {
        "model_version"  : "gpt-oss",
        "prompt_version" : "v1.2",
        "environment"    : "test",
    })
def run_agent(query: str, thread_id: str) -> str:
    """Invoke the finance agent and return the final assistant response text."""
    try:
        response = my_finance_agent.invoke(
            {"messages": [{"role": "user", "content": query}]},
            config={"configurable": {"thread_id": thread_id}},
        )
    except Exception as exc:
        return (
            "Erreur Groq : accès refusé ou paramètres réseau incorrects. "
            "Vérifiez votre GROQ_API_KEY, le modèle utilisé et l’accès internet. "
            f"Détail : {exc}"
        )
    rt = ls.get_current_run_tree()
    messages = response.get("messages", [])
    if rt is not None:
        rt.metadata["query"] = query
        rt.metadata["message_count"] = len(messages)
    if not messages:
        return ""

    final_message = messages[-1]
    content = getattr(final_message, "content", "")

    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts = [
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        ]
        return "\n".join(part for part in text_parts if part)

    return str(content)