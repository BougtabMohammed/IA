from pydantic import BaseModel

class BriefRequest(BaseModel):
    query: str
    thread_id: str

class BriefResponse(BaseModel):
    result: str


# ── ML Tool: Prédiction consommation eau ───────────────────────────────────

class BuildingFeatures(BaseModel):
    """Entrées pour la prédiction de consommation d'eau d'un bâtiment scolaire."""
    Occ: int
    Surf_m2: float
    Sanit_nb: int
    Vert_m2: float = 0
    Et: str
    Cantine: str
    Clim: str
    Region: str


class WaterPredictionResult(BaseModel):
    """Sortie de la prédiction de consommation d'eau."""
    prediction_m3_an: float | None
    prediction_raw: float | None = None
    m3_par_occupant: float | None = None
    region_target_enc: float | None = None
    features_used: dict | None = None
    warnings: list[str] = []
    status: str
    message: str
