import yfinance as yf
import getpass
from langchain.tools import tool
from langchain_community.utilities import SerpAPIWrapper
from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_community.tools.yahoo_finance_news import YahooFinanceNewsTool
from .config import settings
import os
import pickle
import pathlib
import pandas as pd




# ── ML Tool: Prédiction consommation eau ───────────────────────────────────

import numpy as np

# ── Chargement du modèle ────────────────────────────────────────────────────
_MODEL_PATH = pathlib.Path(__file__).parent / "automl_eau_maroc (1).pkl"
_MODEL = None  # lazy singleton


def _load_model():
    if not _MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Modèle introuvable : {_MODEL_PATH}\n"
            "Placez 'automl_eau_maroc (1).pkl' dans le même répertoire que tools.py."
        )
    with open(_MODEL_PATH, "rb") as f:
        return pickle.load(f)


# ── Encodages catégoriels (identiques au notebook) ─────────────────────────

ET_MAP: dict[str, int] = {
    "très_mauvais": 0,
    "mauvais": 1,
    "acceptable": 2,
    "bon": 3,
}

# Target-encoding région — calculé sur le train set.
# ⚠️  Remplacez ces valeurs par votre region_target_map_train issu du notebook.
REGION_TARGET_MAP: dict[str, float] = {
    "Tanger-Tétouan-Al Hoceïma": 3200.0,
    "Oriental": 2800.0,
    "Fès-Meknès": 3100.0,
    "Rabat-Salé-Kénitra": 3400.0,
    "Béni Mellal-Khénifra": 2900.0,
    "Casablanca-Settat": 3600.0,
    "Marrakech-Safi": 3000.0,
    "Drâa-Tafilalet": 2500.0,
    "Souss-Massa": 2700.0,
    "Guelmim-Oued Noun": 2300.0,
    "Laâyoune-Sakia El Hamra": 2200.0,
    "Dakhla-Oued Ed-Dahab": 2100.0,
}
# ⚠️  Remplacez par votre global_mean_y_train
GLOBAL_MEAN_Y_TRAIN: float = 2950.0

# Ordre exact des colonnes attendu par le modèle (= variable FEATURES du notebook)
FEATURES: list[str] = [
    "Occ",
    "Surf_m2",
    "Sanit_nb",
    "Vert_m2",
    "Et_encoded",
    "Cantine_bin",
    "Region_target_enc",
    "Clim_CTA",
    "Clim_Aucune",
    "Surf_par_occ",
    "Ratio_vert",
    "Sanit_par_occ",
    "Charge",
    "Cantine_x_Occ",
    "log_Surf",
    "log_Occ",
]


# ── Contrainte physique post-prédiction ────────────────────────────────────


def enforce_physics(prediction: float, occ: int, surf: float, sanit_nb: int) -> float:
    """
    Reproduit la fonction enforce_physics() du notebook.
    Adaptez les seuils à ceux définis dans votre propre version.
    """
    min_m3 = sanit_nb * 50 + occ * 5  # minimum hydraulique absolu
    max_m3 = occ * 500  # SEUIL_M3_PAR_OCC = 500

    return float(np.clip(prediction, min_m3, max_m3))


# ── Vérification physique préalable ────────────────────────────────────────

SEUIL_SANIT_OCC: float = 0.5


def _check_inputs(case: dict) -> list[str]:
    """Retourne des avertissements non-bloquants (miroir du notebook)."""
    warnings: list[str] = []
    occ = int(case.get("Occ", 1))
    sanit_nb = int(case.get("Sanit_nb", 0))
    ratio = sanit_nb / max(occ, 1)
    if ratio > SEUIL_SANIT_OCC:
        warnings.append(
            f"Ratio sanitaires/occupants = {ratio:.2f} (> {SEUIL_SANIT_OCC}) "
            f"— possible erreur de saisie (Sanit_nb={sanit_nb}, Occ={occ})"
        )
    return warnings


# ── Pipeline de préparation des features ───────────────────────────────────


def _prepare_features(case: dict) -> pd.DataFrame:
    """
    Reproduit exactement le bloc 'Feature Engineering' du notebook :
      encodages → features dérivées → sélection FEATURES (ordre fixe).
    """
    occ = int(case["Occ"])
    surf = float(case["Surf_m2"])
    sanit_nb = int(case["Sanit_nb"])
    vert_m2 = float(case.get("Vert_m2", 0))

    # --- État du bâtiment ---
    et_raw = str(case.get("Et", "")).lower().strip()
    et_enc = ET_MAP.get(et_raw)
    if et_enc is None:
        raise ValueError(
            f"Valeur 'Et' inconnue : '{et_raw}'. Valeurs valides : {list(ET_MAP)}"
        )

    # --- Cantine ---
    cantine_b = 1 if str(case.get("Cantine", "Non")).strip() == "Oui" else 0

    # --- Climatisation (deux dummies comme dans le notebook) ---
    clim_raw = str(case.get("Clim", "Aucune")).strip()
    clim_cta = 1 if clim_raw == "CTA" else 0
    clim_auc = 1 if clim_raw == "Aucune" else 0

    # --- Région : target encoding ---
    region_raw = str(case.get("Region", "")).strip()
    region_enc = REGION_TARGET_MAP.get(region_raw, GLOBAL_MEAN_Y_TRAIN)

    # --- Feature engineering (copie du notebook) ---
    row = {
        "Occ": occ,
        "Surf_m2": surf,
        "Sanit_nb": sanit_nb,
        "Vert_m2": vert_m2,
        "Et_encoded": et_enc,
        "Cantine_bin": cantine_b,
        "Region_target_enc": region_enc,
        "Clim_CTA": clim_cta,
        "Clim_Aucune": clim_auc,
        "Surf_par_occ": surf / (occ + 1),
        "Ratio_vert": vert_m2 / (surf + 1),
        "Sanit_par_occ": sanit_nb / (occ + 1),
        "Charge": occ * surf / 1e6,
        "Cantine_x_Occ": cantine_b * occ,
        "log_Surf": np.log1p(surf),
        "log_Occ": np.log1p(occ),
    }

    return pd.DataFrame([row])[FEATURES]  # ordre FEATURES garanti


# ── LangChain Tool ──────────────────────────────────────────────────────────


@tool
def predict_water_consumption(building_features: dict) -> dict:
    """
    Prédit la consommation annuelle d'eau (m³/an) d'un bâtiment scolaire marocain.

    Paramètres attendus dans building_features :
        Occ       (int)   — Nombre d'occupants
        Surf_m2   (float) — Surface du bâtiment en m²
        Sanit_nb  (int)   — Nombre de sanitaires
        Vert_m2   (float) — Surface espaces verts en m² (défaut 0)
        Et        (str)   — 'très_mauvais' | 'mauvais' | 'acceptable' | 'bon'
        Cantine   (str)   — 'Oui' | 'Non'
        Clim      (str)   — 'Aucune' | 'CTA' | autre
        Region    (str)   — Région administrative du Maroc

    Retourne un dict avec :
        prediction_m3_an  — consommation finale après contrainte physique
        prediction_raw    — sortie brute du modèle (avant enforce_physics)
        m3_par_occupant   — ratio de confort
        region_target_enc — valeur target-encoding utilisée
        features_used     — vecteur complet envoyé au modèle
        warnings          — alertes de cohérence non-bloquantes
        status            — 'success' | 'error'
        message           — résumé lisible
    """
    global _MODEL

    try:
        if _MODEL is None:
            _MODEL = _load_model()

        warnings = _check_inputs(building_features)

        X = _prepare_features(building_features)

        raw = float(_MODEL.predict(X)[0])
        occ = int(building_features["Occ"])
        surf = float(building_features["Surf_m2"])
        sanit = int(building_features["Sanit_nb"])
        final = enforce_physics(raw, occ, surf, sanit)

        region_raw = str(building_features.get("Region", "")).strip()
        region_enc = REGION_TARGET_MAP.get(region_raw, GLOBAL_MEAN_Y_TRAIN)

        return {
            "prediction_m3_an": round(final, 0),
            "prediction_raw": round(raw, 2),
            "m3_par_occupant": round(final / max(occ, 1), 1),
            "region_target_enc": round(region_enc, 0),
            "features_used": X.to_dict(orient="records")[0],
            "warnings": warnings,
            "status": "success",
            "message": (
                f"Prédiction finale : {final:.0f} m³/an "
                f"— soit {final / max(occ, 1):.1f} m³/occupant"
            ),
        }

    except FileNotFoundError as exc:
        return {"prediction_m3_an": None, "status": "error", "message": str(exc)}
    except ValueError as exc:
        return {"prediction_m3_an": None, "status": "error", "message": str(exc)}
    except Exception as exc:
        return {
            "prediction_m3_an": None,
            "status": "error",
            "message": f"Erreur inattendue : {exc}",
        }


# ── Export ──────────────────────────────────────────────────────────────────
tools = [
    predict_water_consumption,
]
