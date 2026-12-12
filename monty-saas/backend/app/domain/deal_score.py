"""Deal Score explicable : adéquation acquéreur / bien, sans donnée inventée.

Chaque composante est calculée à partir des seules données fournies. Une composante
dont les données manquent n'est jamais estimée : elle est retirée du calcul, les
poids restants sont renormalisés, la confiance baisse et la donnée manquante est
listée explicitement dans `missing_data`.
"""

from __future__ import annotations

from dataclasses import dataclass

COMPONENT_WEIGHTS: dict[str, float] = {
    "criteria": 35.0,
    "price": 25.0,
    "location": 15.0,
    "features": 10.0,
    "risks": 10.0,
    "data_quality": 5.0,
}

COMPONENT_LABELS: dict[str, str] = {
    "criteria": "Adéquation aux critères",
    "price": "Positionnement prix",
    "location": "Localisation",
    "features": "Caractéristiques du bien",
    "risks": "Risques identifiés",
    "data_quality": "Qualité des données",
}

DPE_POOR = {"F", "G"}
DPE_GOOD = {"A", "B", "C"}

MATCH_THRESHOLD = 65


@dataclass(frozen=True)
class DealScoreInput:
    """Entrée du Deal Score. Tous les montants sont en euros, surfaces en m²."""

    # Acquéreur
    budget_max: int
    budget_min: int = 0
    sectors: tuple[str, ...] = ()
    property_types: tuple[str, ...] = ()
    min_surface: float = 0.0
    max_surface: float | None = None
    min_rooms: int = 0
    max_rooms: int | None = None
    min_bedrooms: int = 0
    max_bedrooms: int | None = None
    essential_criteria: tuple[str, ...] = ()
    financing: str = ""
    maturity: str = ""

    # Bien
    price: int = 0
    estimated_works: int = 0
    surface: float = 0.0
    rooms: int = 0
    bedrooms: int = 0
    property_type: str = ""
    sector: str = ""
    city: str = ""
    dpe: str = ""
    exterior: str = ""
    parking: str = ""
    environment: str = ""
    transports: str = ""
    floor: str = ""

    # Marché (données vérifiées uniquement)
    market_median_price_m2: float | None = None
    market_comparables: int = 0
    market_data_is_live: bool = False
    market_is_synthetic: bool = False
    market_freshness_days: int | None = None
    market_source: str = ""


@dataclass(frozen=True)
class DealScoreComponent:
    key: str
    label: str
    score: float | None
    weight: float
    reasons: tuple[str, ...] = ()
    alerts: tuple[str, ...] = ()

    def as_dict(self) -> dict:
        return {
            "key": self.key,
            "label": self.label,
            "score": None if self.score is None else round(self.score, 1),
            "weight": self.weight,
            "reasons": list(self.reasons),
            "alerts": list(self.alerts),
        }


@dataclass(frozen=True)
class DealScoreResult:
    score: int
    grade: str
    confidence: float
    confidence_label: str
    is_reliable: bool
    components: tuple[DealScoreComponent, ...]
    reasons: tuple[str, ...]
    alerts: tuple[str, ...]
    missing_data: tuple[str, ...]
    price_per_m2: float | None
    market_price_per_m2: float | None
    price_gap_percent: float | None
    matched: bool

    def as_dict(self) -> dict:
        return {
            "score": self.score,
            "grade": self.grade,
            "confidence": self.confidence,
            "confidence_label": self.confidence_label,
            "is_reliable": self.is_reliable,
            "matched": self.matched,
            "threshold": MATCH_THRESHOLD,
            "components": [c.as_dict() for c in self.components],
            "reasons": list(self.reasons),
            "alerts": list(self.alerts),
            "missing_data": list(self.missing_data),
            "price_per_m2": None if self.price_per_m2 is None else round(self.price_per_m2, 1),
            "market_price_per_m2": (
                None if self.market_price_per_m2 is None else round(self.market_price_per_m2, 1)
            ),
            "price_gap_percent": (
                None if self.price_gap_percent is None else round(self.price_gap_percent, 1)
            ),
        }


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def _norm(value: str) -> str:
    return " ".join((value or "").lower().replace("-", " ").replace("'", " ").split())


def _criteria_component(data: DealScoreInput) -> DealScoreComponent:
    reasons: list[str] = []
    alerts: list[str] = []
    checks: list[tuple[float, float]] = []  # (score, poids)

    if data.budget_max <= 0:
        return DealScoreComponent(
            key="criteria",
            label=COMPONENT_LABELS["criteria"],
            score=None,
            weight=COMPONENT_WEIGHTS["criteria"],
            alerts=("Budget acquéreur inconnu : adéquation non calculable.",),
        )

    total_cost = max(0, data.price) + max(0, data.estimated_works)
    ratio = total_cost / data.budget_max
    if ratio <= 1.0:
        checks.append((100.0, 3.0))
        reasons.append(
            f"Coût total {total_cost:,} € dans le budget de {data.budget_max:,} €.".replace(",", " ")
        )
    elif ratio <= 1.05:
        checks.append((72.0, 3.0))
        alerts.append("Coût total légèrement au-dessus du budget (≤ 5 %).")
    elif ratio <= 1.10:
        checks.append((40.0, 3.0))
        alerts.append("Coût total au-dessus du budget (5 à 10 %).")
    else:
        checks.append((5.0, 3.0))
        alerts.append("Coût total très supérieur au budget (> 10 %).")

    if data.budget_min > 0 and data.price < data.budget_min:
        checks.append((60.0, 0.5))
        alerts.append("Prix sous le budget plancher : vérifier le projet réel du client.")

    if data.min_surface > 0:
        if data.surface >= data.min_surface:
            checks.append((100.0, 1.5))
            reasons.append(f"Surface {data.surface:g} m² conforme au minimum demandé.")
        elif data.surface >= data.min_surface * 0.95:
            checks.append((60.0, 1.5))
            alerts.append("Surface légèrement inférieure au minimum demandé (≤ 5 %).")
        else:
            checks.append((0.0, 1.5))
            alerts.append("Surface inférieure au minimum demandé.")

    if data.max_surface is not None and data.surface > data.max_surface:
        checks.append((40.0, 0.75))
        alerts.append("Surface supérieure au maximum demandé.")

    if data.min_rooms > 0:
        if data.rooms >= data.min_rooms:
            checks.append((100.0, 1.0))
            reasons.append(f"{data.rooms} pièces conformes au minimum demandé.")
        else:
            checks.append((0.0, 1.0))
            alerts.append(f"Nombre de pièces insuffisant ({data.rooms} < {data.min_rooms}).")

    if data.max_rooms is not None and data.rooms > data.max_rooms:
        checks.append((50.0, 0.5))
        alerts.append("Nombre de pièces supérieur au maximum demandé.")

    if data.min_bedrooms > 0:
        if data.bedrooms >= data.min_bedrooms:
            checks.append((100.0, 0.75))
            reasons.append(f"{data.bedrooms} chambres conformes au minimum demandé.")
        else:
            checks.append((0.0, 0.75))
            alerts.append(f"Chambres insuffisantes ({data.bedrooms} < {data.min_bedrooms}).")

    if data.max_bedrooms is not None and data.bedrooms > data.max_bedrooms:
        checks.append((60.0, 0.5))
        alerts.append("Chambres supérieures au maximum demandé.")

    type_mismatch = False
    if data.property_types:
        wanted = {_norm(t) for t in data.property_types if t.strip()}
        if wanted:
            if _norm(data.property_type) in wanted:
                checks.append((100.0, 1.0))
                reasons.append(f"Typologie « {data.property_type} » conforme à la recherche.")
            else:
                type_mismatch = True
                checks.append((0.0, 1.0))
                alerts.append(
                    f"Typologie « {data.property_type or 'inconnue'} » hors des types recherchés."
                )

    if not checks:
        return DealScoreComponent(
            key="criteria",
            label=COMPONENT_LABELS["criteria"],
            score=None,
            weight=COMPONENT_WEIGHTS["criteria"],
            alerts=("Aucun critère immobilier renseigné : adéquation non calculable.",),
        )

    weight_sum = sum(w for _, w in checks)
    score = sum(s * w for s, w in checks) / weight_sum if weight_sum else 0.0

    readiness = _buyer_readiness(data)
    if readiness:
        score = _clamp(score + readiness[0])
        (reasons if readiness[0] >= 0 else alerts).append(readiness[1])

    # Dépassement de budget ou typologie hors demande : critère rédhibitoire,
    # le score est plafonné au lieu d'être dilué dans la moyenne.
    if ratio > 1.10:
        score = min(score, 20.0)
    elif ratio > 1.05:
        score = min(score, 55.0)
    if type_mismatch:
        score = min(score, 40.0)

    return DealScoreComponent(
        key="criteria",
        label=COMPONENT_LABELS["criteria"],
        score=_clamp(score),
        weight=COMPONENT_WEIGHTS["criteria"],
        reasons=tuple(reasons),
        alerts=tuple(alerts),
    )


def _buyer_readiness(data: DealScoreInput) -> tuple[float, str] | None:
    financing = _norm(data.financing)
    maturity = _norm(data.maturity)
    if financing in {"cash", "comptant", "preapproved", "pre approuve", "accord de principe"}:
        return 4.0, "Financement déjà validé : projet crédible."
    if financing in {"to_validate", "a valider", "non valide", "inconnu"}:
        return -4.0, "Financement non validé : risque de blocage en cours de dossier."
    if maturity in {"hot", "chaud", "actif"}:
        return 3.0, "Acquéreur à maturité avancée (projet actif)."
    if maturity in {"cold", "froid", "veille"}:
        return -3.0, "Acquéreur en veille : intention d'achat à confirmer."
    return None


def _price_component(
    data: DealScoreInput, price_per_m2: float | None
) -> DealScoreComponent:
    if data.market_is_synthetic:
        return DealScoreComponent(
            key="price",
            label=COMPONENT_LABELS["price"],
            score=None,
            weight=COMPONENT_WEIGHTS["price"],
            alerts=("Référentiel de prix synthétique : positionnement non évalué.",),
        )
    if not data.market_median_price_m2 or data.market_median_price_m2 <= 0:
        return DealScoreComponent(
            key="price",
            label=COMPONENT_LABELS["price"],
            score=None,
            weight=COMPONENT_WEIGHTS["price"],
            alerts=("Prix de marché indisponible : positionnement non évalué.",),
        )
    if data.market_comparables < 3:
        return DealScoreComponent(
            key="price",
            label=COMPONENT_LABELS["price"],
            score=None,
            weight=COMPONENT_WEIGHTS["price"],
            alerts=(
                f"Moins de 3 comparables ({data.market_comparables}) : positionnement non évalué.",
            ),
        )
    if price_per_m2 is None or price_per_m2 <= 0:
        return DealScoreComponent(
            key="price",
            label=COMPONENT_LABELS["price"],
            score=None,
            weight=COMPONENT_WEIGHTS["price"],
            alerts=("Surface ou prix inexploitable : positionnement non évalué.",),
        )

    gap = (price_per_m2 - data.market_median_price_m2) / data.market_median_price_m2
    if gap <= -0.10:
        score, reason = 100.0, "Décote ≥ 10 % par rapport au marché de référence."
    elif gap <= -0.03:
        score, reason = 85.0, "Prix légèrement sous le marché de référence."
    elif gap <= 0.03:
        score, reason = 70.0, "Prix cohérent avec le marché de référence."
    elif gap <= 0.10:
        score, reason = 50.0, "Prix au-dessus du marché de référence (3 à 10 %)."
    elif gap <= 0.20:
        score, reason = 30.0, "Prix nettement au-dessus du marché (10 à 20 %)."
    else:
        score, reason = 10.0, "Prix très supérieur au marché (> 20 %)."

    source = data.market_source or "source non précisée"
    return DealScoreComponent(
        key="price",
        label=COMPONENT_LABELS["price"],
        score=score,
        weight=COMPONENT_WEIGHTS["price"],
        reasons=(f"{reason} ({source}, {data.market_comparables} comparables).",),
        alerts=() if gap <= 0.10 else ("Écart de prix à justifier avant toute offre.",),
    )


def _location_component(data: DealScoreInput) -> DealScoreComponent:
    sectors = [s for s in data.sectors if s.strip()]
    if not sectors:
        return DealScoreComponent(
            key="location",
            label=COMPONENT_LABELS["location"],
            score=None,
            weight=COMPONENT_WEIGHTS["location"],
            alerts=("Secteurs recherchés non renseignés : localisation non évaluée.",),
        )

    prop_sector = _norm(data.sector)
    prop_city = _norm(data.city)
    wanted = [_norm(s) for s in sectors]

    if prop_sector and prop_sector in wanted:
        return DealScoreComponent(
            key="location",
            label=COMPONENT_LABELS["location"],
            score=100.0,
            weight=COMPONENT_WEIGHTS["location"],
            reasons=(f"Secteur « {data.sector} » explicitement recherché.",),
        )

    prop_tokens = set(prop_sector.split()) | set(prop_city.split())
    for candidate in wanted:
        candidate_tokens = {t for t in candidate.split() if len(t) >= 3}
        if candidate_tokens and candidate_tokens & prop_tokens:
            return DealScoreComponent(
                key="location",
                label=COMPONENT_LABELS["location"],
                score=75.0,
                weight=COMPONENT_WEIGHTS["location"],
                reasons=(f"Localisation proche d'un secteur recherché ({data.sector or data.city}).",),
            )

    if prop_city and any(prop_city in c or c in prop_city for c in wanted):
        return DealScoreComponent(
            key="location",
            label=COMPONENT_LABELS["location"],
            score=55.0,
            weight=COMPONENT_WEIGHTS["location"],
            reasons=(f"Commune correspondante ({data.city}).",),
            alerts=("Secteur précis non confirmé.",),
        )

    return DealScoreComponent(
        key="location",
        label=COMPONENT_LABELS["location"],
        score=25.0,
        weight=COMPONENT_WEIGHTS["location"],
        alerts=(
            f"Bien situé hors des secteurs recherchés ({data.sector or data.city or 'localisation inconnue'}).",
        ),
    )


def _features_component(data: DealScoreInput) -> DealScoreComponent:
    criteria = [c for c in data.essential_criteria if c.strip()]
    if not criteria:
        return DealScoreComponent(
            key="features",
            label=COMPONENT_LABELS["features"],
            score=None,
            weight=COMPONENT_WEIGHTS["features"],
            alerts=("Aucun critère essentiel renseigné : caractéristiques non évaluées.",),
        )

    blob = _norm(
        f"{data.exterior} {data.parking} {data.environment} {data.transports} "
        f"{data.floor} dpe {data.dpe}"
    )
    matched: list[str] = []
    missed: list[str] = []
    for criterion in criteria:
        token = _norm(criterion)
        if "terrasse" in token and ("terrasse" in blob or "jardin" in blob):
            matched.append(criterion)
        elif "parking" in token and ("garage" in blob or "box" in blob or "stationnement" in blob):
            matched.append(criterion)
        elif "tram" in token and "tram" in blob:
            matched.append(criterion)
        elif "calme" in token and "calme" in blob:
            matched.append(criterion)
        elif "ascenseur" in token and "ascenseur" in blob:
            matched.append(criterion)
        elif "dernier" in token and "dernier" in blob:
            matched.append(criterion)
        elif "dpe" in token and data.dpe.upper() in DPE_GOOD:
            matched.append(criterion)
        else:
            missed.append(criterion)

    score = 100.0 * len(matched) / len(criteria)
    reasons = [f"Critère respecté : {c}." for c in matched]
    alerts = [f"Critère non retrouvé dans l'annonce : {c}." for c in missed]
    return DealScoreComponent(
        key="features",
        label=COMPONENT_LABELS["features"],
        score=score,
        weight=COMPONENT_WEIGHTS["features"],
        reasons=tuple(reasons),
        alerts=tuple(alerts),
    )


def _risks_component(data: DealScoreInput) -> DealScoreComponent:
    score = 100.0
    alerts: list[str] = []
    reasons: list[str] = []

    dpe = (data.dpe or "").upper()
    if dpe in DPE_POOR:
        score -= 30
        alerts.append(f"DPE {dpe} : passoire énergétique, travaux ou décote attendus.")
    elif not dpe:
        score -= 15
        alerts.append("DPE non communiqué : diagnostic à obtenir.")
    elif dpe in DPE_GOOD:
        reasons.append(f"DPE {dpe} : performance énergétique favorable.")

    if data.price > 0:
        works_ratio = max(0, data.estimated_works) / data.price
        if works_ratio >= 0.25:
            score -= 35
            alerts.append("Travaux estimés ≥ 25 % du prix : risque budgétaire majeur.")
        elif works_ratio >= 0.15:
            score -= 20
            alerts.append("Travaux estimés ≥ 15 % du prix : à intégrer au plan de financement.")
        elif works_ratio > 0:
            reasons.append("Travaux estimés contenus par rapport au prix.")

    floor = _norm(data.floor)
    if "sans asc" in floor and "rdc" not in floor and "plain" not in floor:
        score -= 10
        alerts.append("Étage sans ascenseur : frein possible pour certains acquéreurs.")

    environment = _norm(data.environment)
    if any(token in environment for token in ("bruit", "passant", "axe")):
        score -= 15
        alerts.append("Environnement signalé comme bruyant ou sur axe passant.")

    if data.surface <= 0:
        score -= 10
        alerts.append("Surface non renseignée : risque d'erreur d'estimation.")

    return DealScoreComponent(
        key="risks",
        label=COMPONENT_LABELS["risks"],
        score=_clamp(score),
        weight=COMPONENT_WEIGHTS["risks"],
        reasons=tuple(reasons),
        alerts=tuple(alerts),
    )


def _data_quality_component(data: DealScoreInput) -> DealScoreComponent:
    if not data.market_median_price_m2:
        return DealScoreComponent(
            key="data_quality",
            label=COMPONENT_LABELS["data_quality"],
            score=20.0,
            weight=COMPONENT_WEIGHTS["data_quality"],
            alerts=("Aucune donnée de marché disponible pour ce bien.",),
        )
    if data.market_is_synthetic:
        return DealScoreComponent(
            key="data_quality",
            label=COMPONENT_LABELS["data_quality"],
            score=25.0,
            weight=COMPONENT_WEIGHTS["data_quality"],
            alerts=("Données de marché synthétiques : non comparables à des transactions réelles.",),
        )

    freshness = data.market_freshness_days
    if data.market_comparables >= 5 and data.market_data_is_live and (freshness is None or freshness <= 90):
        return DealScoreComponent(
            key="data_quality",
            label=COMPONENT_LABELS["data_quality"],
            score=100.0,
            weight=COMPONENT_WEIGHTS["data_quality"],
            reasons=("Données de marché récentes et suffisamment nombreuses.",),
        )
    if data.market_comparables >= 3 and (freshness is None or freshness <= 365):
        return DealScoreComponent(
            key="data_quality",
            label=COMPONENT_LABELS["data_quality"],
            score=75.0,
            weight=COMPONENT_WEIGHTS["data_quality"],
            reasons=("Base de comparables exploitable.",),
        )
    return DealScoreComponent(
        key="data_quality",
        label=COMPONENT_LABELS["data_quality"],
        score=45.0,
        weight=COMPONENT_WEIGHTS["data_quality"],
        alerts=("Données de marché anciennes ou peu nombreuses : prudence sur le prix.",),
    )


def _grade(score: int, reliable: bool) -> str:
    if not reliable:
        return "À confirmer"
    if score >= 80:
        return "Excellent"
    if score >= MATCH_THRESHOLD:
        return "Bon"
    if score >= 50:
        return "Moyen"
    return "Faible"


def _confidence_label(confidence: float) -> str:
    if confidence >= 0.75:
        return "Élevée"
    if confidence >= 0.5:
        return "Moyenne"
    return "Faible"


def compute_deal_score(data: DealScoreInput) -> DealScoreResult:
    """Calcule un score 0-100 décomposé, avec confiance et données manquantes explicites."""
    price_per_m2 = None
    if data.surface > 0 and data.price > 0:
        price_per_m2 = data.price / data.surface

    components = (
        _criteria_component(data),
        _price_component(data, price_per_m2),
        _location_component(data),
        _features_component(data),
        _risks_component(data),
        _data_quality_component(data),
    )

    available = [c for c in components if c.score is not None]
    available_weight = sum(c.weight for c in available)
    total_weight = sum(COMPONENT_WEIGHTS.values())
    score = (
        sum(c.score * c.weight for c in available) / available_weight  # type: ignore[operator]
        if available_weight
        else 0.0
    )

    missing: list[str] = []
    if data.market_is_synthetic:
        missing.append("données de marché synthétiques (non réelles)")
    elif not data.market_median_price_m2:
        missing.append("prix de marché de référence")
    elif data.market_comparables < 3:
        missing.append("au moins 3 comparables de marché")
    if not data.sectors:
        missing.append("secteurs recherchés")
    if not data.essential_criteria:
        missing.append("critères essentiels")
    if not (data.dpe or "").strip():
        missing.append("DPE")

    quality = next((c.score for c in components if c.key == "data_quality"), None) or 0.0
    coverage = available_weight / total_weight if total_weight else 0.0
    confidence = coverage * (0.55 + 0.45 * quality / 100.0)

    financing = _norm(data.financing)
    if financing in {"cash", "comptant", "preapproved", "pre approuve", "accord de principe"}:
        confidence += 0.05
    elif financing in {"to_validate", "a valider", "non valide", "inconnu"}:
        confidence -= 0.05
    confidence = max(0.0, min(1.0, confidence))

    reliable = confidence >= 0.5 and coverage >= 0.6
    final_score = int(round(_clamp(score)))

    reasons: list[str] = []
    alerts: list[str] = []
    for component in components:
        reasons.extend(component.reasons)
        alerts.extend(component.alerts)

    if not reliable:
        alerts.append(
            "Score indicatif : données insuffisantes pour une recommandation ferme."
        )

    gap = None
    if price_per_m2 is not None and data.market_median_price_m2:
        gap = (price_per_m2 - data.market_median_price_m2) / data.market_median_price_m2 * 100.0

    return DealScoreResult(
        score=final_score,
        grade=_grade(final_score, reliable),
        confidence=round(confidence, 2),
        confidence_label=_confidence_label(confidence),
        is_reliable=reliable,
        components=components,
        reasons=tuple(dict.fromkeys(reasons)),
        alerts=tuple(dict.fromkeys(alerts)),
        missing_data=tuple(dict.fromkeys(missing)),
        price_per_m2=price_per_m2,
        market_price_per_m2=data.market_median_price_m2,
        price_gap_percent=gap,
        matched=reliable and final_score >= MATCH_THRESHOLD,
    )
