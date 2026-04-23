import argparse

from langsmith import Client

from app.agent import my_finance_agent
from app.config import settings
from langsmith.schemas import Run, Example

from langchain_groq import ChatGroq
from openevals.llm import create_llm_as_judge

STATIC_EXAMPLES = [
    {
        "inputs": {
            "Occ": 300,
            "Surf_m2": 1200,
            "Sanit_nb": 12,
            "Vert_m2": 100,
            "Et": "bon",
            "Cantine": "Oui",
            "Clim": "CTA",
            "Region": "Casablanca-Settat"
        },
        "outputs": {
            "expected_keywords": ["consommation", "m³/an", "occupant", "prédiction", "justification", "normes", "incertitude"]
        },
    },
    {
        "inputs": {
            "Occ": 120,
            "Surf_m2": 600,
            "Sanit_nb": 6,
            "Vert_m2": 0,
            "Et": "acceptable",
            "Cantine": "Non",
            "Clim": "Aucune",
            "Region": "Fès-Meknès"
        },
        "outputs": {
            "expected_keywords": ["consommation", "m³/an", "occupant", "prédiction", "justification", "normes", "incertitude"]
        },
    },
]

LIVE_BOOTSTRAP_QUERIES = [
    {
        "Occ": 200,
        "Surf_m2": 900,
        "Sanit_nb": 8,
        "Vert_m2": 50,
        "Et": "mauvais",
        "Cantine": "Oui",
        "Clim": "Aucune",
        "Region": "Rabat-Salé-Kénitra"
    },
    {
        "Occ": 80,
        "Surf_m2": 400,
        "Sanit_nb": 4,
        "Vert_m2": 20,
        "Et": "très_mauvais",
        "Cantine": "Non",
        "Clim": "CTA",
        "Region": "Souss-Massa"
    },
]


def get_or_create_dataset(client: Client, dataset_name: str):
    """Create dataset if missing, otherwise reuse existing one."""
    try:
        dataset = client.create_dataset(
            dataset_name=dataset_name,
            description="Ground truth Q&A pairs for the Finance Analyst Agent",
        )
        return dataset, True
    except Exception as exc:
        # LangSmith raises when a dataset with the same name already exists.
        if "already exists" in str(exc).lower():
            dataset = client.read_dataset(dataset_name=dataset_name)
            return dataset, False
        raise


def create_dataset(dataset_name: str, include_live: bool) -> None:
    client = Client()
    dataset, created = get_or_create_dataset(client, dataset_name)

    if created:
        client.create_examples(dataset_id=dataset.id, examples=STATIC_EXAMPLES)
        print(f"Dataset created: {dataset.id}")
    else:
        print(f"Dataset already exists, reusing: {dataset.id}")

    if not include_live:
        return

    live_examples = [auto_label_example(ticker, question) for ticker, question in LIVE_BOOTSTRAP_QUERIES]
    client.create_examples(dataset_id=dataset.id, examples=live_examples)
    print(f"Added {len(live_examples)} live examples")


def auto_label_example(building_features: dict) -> dict:
    config = {"configurable": {"thread_id": f"bootstrap-{building_features.get('Region','')}-{building_features.get('Occ','')}"}}
    from app.agent import run_agent
    # Compose a prompt for HydroSim-Orchestrator
    prompt = (
        f"Simuler la consommation d'eau pour un bâtiment scolaire avec les caractéristiques suivantes : "
        f"Occupants={building_features['Occ']}, Surface={building_features['Surf_m2']} m², Sanitaires={building_features['Sanit_nb']}, "
        f"Espaces verts={building_features['Vert_m2']} m², État={building_features['Et']}, Cantine={building_features['Cantine']}, "
        f"Climatisation={building_features['Clim']}, Région={building_features['Region']}."
    )
    result = run_agent(prompt, config["configurable"]["thread_id"])
    return {
        "inputs": building_features,
        "outputs": {"expected": result},
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a LangSmith dataset for FinBot evals.")
    parser.add_argument(
        "--dataset-name",
        default="finbot-evals-v2",
        help="LangSmith dataset name to create.",
    )
    parser.add_argument(
        "--include-live",
        action="store_true",
        help="Also generate live examples by invoking the finance agent.",
    )
    parser.add_argument(
        "--evaluate",
        action="store_true",
        help="Run evaluators against the dataset after ensuring it exists.",
    )
    parser.add_argument(
        "--experiment-prefix",
        default="finbot-v2-groq",
        help="Experiment name prefix to use for LangSmith evaluation runs.",
    )
    return parser.parse_args()

def has_all_required_sections(run: Run, example: Example) -> dict:
    """Vérifie que toutes les sections attendues sont présentes dans la réponse HydroSim-Orchestrator."""
    output = run.outputs.get("output", "")
    required = [
        "Métadonnées extraites",
        "Données similaires",
        "Normes applicables",
        "Prédiction ML",
        "Justification croisée",
        "Facteurs d’incertitude"
    ]
    missing = [s for s in required if s not in output]
    return {
        "key": "has_required_sections",
        "score": int(len(missing) == 0),
        "comment": f"Missing: {missing}" if missing else "Toutes les sections présentes ✅"
    }


def contains_expected_keywords(run: Run, example: Example) -> dict:
    """Check response includes keywords from the expected output."""
    output   = run.outputs.get("output", "").lower()
    keywords = example.outputs.get("expected_keywords", [])

    if not keywords:
        return {"key": "keyword_coverage", "score": 1, "comment": "No keywords to check"}

    found   = [kw for kw in keywords if kw.lower() in output]
    coverage = len(found) / len(keywords)

    return {
        "key":     "keyword_coverage",
        "score":   round(coverage, 2),
        "comment": f"Found {len(found)}/{len(keywords)}: {found}"
    }


def response_is_concise(run: Run, example: Example) -> dict:
    """Flag responses over 350 words — agent may be rambling."""
    word_count = len(run.outputs.get("output", "").split())
    return {
        "key":     "is_concise",
        "score":   int(word_count <= 350),
        "comment": f"Word count: {word_count} ({'OK' if word_count <= 350 else 'TOO LONG'})"
    }


def region_mentioned_in_output(run: Run, example: Example) -> dict:
    """Vérifie que la région du bâtiment est mentionnée dans la réponse."""
    region = example.inputs.get("Region", "")
    output = run.outputs.get("output", "")
    found = region.lower() in output.lower() if region else True
    return {
        "key": "region_present",
        "score": int(found),
        "comment": f"Région '{region}' {'trouvée' if found else 'ABSENTE'} dans la réponse"
    }

ACCURACY_PROMPT = """Vous êtes un expert en gestion de l'eau scolaire. Évaluez la justesse de la simulation générée par l'IA.

Entrées (caractéristiques du bâtiment) : {inputs}
Réponse IA (ce que l'agent a dit) : {outputs}
Référence attendue : {reference_outputs}

Notez la réponse sur la JUSTESSE de 0.0 à 1.0 :
    1.0 = Toutes les données clés sont correctes et complètes
    0.7 = Globalement correct, quelques imprécisions mineures
    0.4 = Partiellement correct, détails importants manquants
    0.0 = Incorrect ou trompeur

Répondez UNIQUEMENT en JSON : {{"score": <float>, "reasoning": "<une phrase>"}}"""

ACTIONABILITY_PROMPT = """Vous évaluez si la simulation d'eau est exploitable pour un gestionnaire.

Rapport : {outputs}

Un rapport exploitable :
- Donne une estimation chiffrée de la consommation annuelle
- Mentionne au moins un facteur d'incertitude ou de justification
- Fait référence à une norme ou donnée historique

Notez de 0.0 à 1.0 pour EXPLOITABILITÉ.
Répondez UNIQUEMENT en JSON : {{"score": <float>, "reasoning": "<une phrase>"}}"""

HALLUCINATION_PROMPT = """Vous auditez une simulation IA pour hallucinations.

Rapport : {outputs}

Hallucinations : chiffres inventés, normes fictives, incohérences manifestes.

Notez de 0.0 à 1.0 pour ANCRAGE (1.0 = aucune hallucination, 0.0 = hallucinations claires).
Répondez UNIQUEMENT en JSON : {{"score": <float>, "reasoning": "<une phrase>"}}"""

def run_hydrosim(inputs: dict) -> dict:
    from app.agent import run_agent
    # Compose a prompt for HydroSim-Orchestrator
    prompt = (
        f"Simuler la consommation d'eau pour un bâtiment scolaire avec les caractéristiques suivantes : "
        f"Occupants={inputs['Occ']}, Surface={inputs['Surf_m2']} m², Sanitaires={inputs['Sanit_nb']}, "
        f"Espaces verts={inputs['Vert_m2']} m², État={inputs['Et']}, Cantine={inputs['Cantine']}, "
        f"Climatisation={inputs['Clim']}, Région={inputs['Region']}."
    )
    result = run_agent(prompt, f"eval-{inputs.get('Region','')}-{inputs.get('Occ','')}")
    return {"output": result}

def build_judge_evaluators() -> list:
    if not settings.groq_api_key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Set it in your .env/app/.env so evaluation judges can run."
        )

    groq_judge = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0,
        api_key=settings.groq_api_key,
    )

    accuracy_evaluator = create_llm_as_judge(
        prompt=ACCURACY_PROMPT,
        judge=groq_judge,
        feedback_key="accuracy",
    )
    actionability_evaluator = create_llm_as_judge(
        prompt=ACTIONABILITY_PROMPT,
        judge=groq_judge,
        feedback_key="actionability",
    )
    hallucination_evaluator = create_llm_as_judge(
        prompt=HALLUCINATION_PROMPT,
        judge=groq_judge,
        feedback_key="groundedness",
    )

    return [
        has_all_required_sections,
        contains_expected_keywords,
        response_is_concise,
        region_mentioned_in_output,
        accuracy_evaluator,
        actionability_evaluator,
        hallucination_evaluator,
    ]


def evaluate_dataset(dataset_name: str, experiment_prefix: str) -> None:
    client = Client()
    results = client.evaluate(
        run_hydrosim,
        data=dataset_name,
        evaluators=build_judge_evaluators(),
        experiment_prefix=experiment_prefix,
        metadata={
            "model": "llama-3.3",
            "prompt_version": "v1.2",
            "memory": "SqliteSaver",
        },
        max_concurrency=2,
    )
    print(f"View results: {results.experiment_name}")

if __name__ == "__main__":
    arguments = parse_args()
    create_dataset(arguments.dataset_name, arguments.include_live)
    if arguments.evaluate:
        evaluate_dataset(arguments.dataset_name, arguments.experiment_prefix)
