from datetime import date
from django.db.models import F, Case, When, Value, FloatField, ExpressionWrapper
from django.db.models.functions import Now, Extract
from django.contrib.postgres.search import TrigramSimilarity
from django.db import transaction
from apps.products.models import Product
from apps.essentials.food_kcal_lookup import estimate_kcal_for_product
from apps.essentials.product_suggestion_utils import (
    build_slug,
    build_short_description,
    build_reasoning_list,
)
from apps.essentials.text_match import contains_any, normalize_text
from .models import Recommendation
import logging
from typing import Any, List, Optional
from apps.products.models import Product
import math

from django.db.models import Sum


logger = logging.getLogger(__name__)

ACTION_REASON_MAP = {
    "search": "Sesuai dengan pencarian kamu",
    "view": "Baru saja kamu lihat",
    "cart": "Pernah kamu masukkan ke keranjang",
    "order": "Pernah kamu beli sebelumnya",
    "favorite": "Kamu tandai sebagai favorit",
    "unfavorite": "Kamu hapus dari favorit",
    "calculator_recommendation": "rekomendasi kalkulator",
}

ACTION_WEIGHTS = {
    "search": 1.0,
    "view": 2.0,
    "cart": 3.0,
    "order": 5.0,
    "favorite": 1.5,
    "unfavorite": -1.0,
    "calculator_recommendation": 2.5,
}


def add_recommendation_action(user, product, action_type):
    """
    Add or update recommendation score when user interacts with product.
    Legacy-style incremental approach.
    """
    weight = ACTION_WEIGHTS.get(action_type, 1.0)

    rec, created = Recommendation.objects.get_or_create(
        user=user, product=product,
        defaults={"last_action": action_type, "score": weight},
    )
    if not created:
        rec.score += weight
        rec.last_action = action_type
        rec.save(update_fields=["score", "last_action", "updated_at"])
    return rec


def update_recommendation(user, product, action_type: str):

    if not user or user.is_anonymous:
        return None

    if action_type not in ACTION_REASON_MAP:
        # Unknown/unsupported action; ignore safely
        return None

    weight = ACTION_WEIGHTS.get(action_type, 0.0)

    with transaction.atomic():
        rec, created = Recommendation.objects.select_for_update().get_or_create(
            user=user,
            product=product,
        )

        # Update counts ---
        if action_type == "search":
            rec.search_count = (rec.search_count or 0) + 1
        elif action_type == "view":
            rec.view_count = (rec.view_count or 0) + 1
        elif action_type == "cart":
            rec.add_to_cart_count = (rec.add_to_cart_count or 0) + 1
        elif action_type == "order":
            rec.checkout_count = (rec.checkout_count or 0) + 1
        elif action_type == "favorite":
            rec.favorite_count = (rec.favorite_count or 0) + 1
        elif action_type == "unfavorite":
            # Reduce favorite_count, but never below 0
            current = rec.favorite_count or 0
            rec.favorite_count = max(current - 1, 0)
        elif action_type == "calculator_recommendation":
            rec.calculator_recommendation_count = (rec.calculator_recommendation_count or 0) + 1

        # Apply weighted score change ---
        if weight != 0.0:
            current_score = rec.score or 0.0
            rec.score = current_score + weight

            # Safety: don't let score go negative
            if rec.score < 0:
                rec.score = 0.0

        # Meta info ---
        rec.last_action = action_type
        rec.reason = ACTION_REASON_MAP.get(action_type)

        rec.save()
        return rec


def get_personalized_recommended_products(user, *, limit=8, exclude_ids=None):
    """
    Personalized recommendations for a user:
    - takes Recommendation(user=user)
    - applies freshness decay (newer updated_at slightly boosted)
    - returns Product queryset/list in ranked order
    """
    exclude_ids = set(exclude_ids or [])

    if not user or user.is_anonymous:
        return []

    age_seconds = Extract(Now() - F("updated_at"), "epoch")
    age_days = ExpressionWrapper(
        age_seconds / Value(86400.0), output_field=FloatField())

    recs = (
        Recommendation.objects.filter(user=user)
        .exclude(product_id__in=exclude_ids)
        .annotate(age_days=age_days)
        .annotate(
            weighted_score=ExpressionWrapper(
                F("score") * Value(0.8) + (Value(1.0) /
                                           (Value(1.0) + F("age_days"))) * Value(0.2),
                output_field=FloatField(),
            )
        )
        .order_by("-weighted_score")
        .values_list("product_id", flat=True)[:limit]
    )

    product_ids = list(recs)
    if not product_ids:
        return []

    # Preserve order in python (simple + safe)
    products = Product.objects.filter(is_active=True, id__in=product_ids).select_related(
        "category").prefetch_related("variants", "images")
    product_map = {p.id: p for p in products}
    ordered = [product_map[pid] for pid in product_ids if pid in product_map]
    return ordered


def get_global_top_recommended_products(*, limit=8, exclude_ids=None):
    """
    Global recommendations (across all users):
    Sum(Recommendation.score) by product.
    """
    exclude_ids = set(exclude_ids or [])

    top = (
        Recommendation.objects
        .exclude(product_id__in=exclude_ids)
        .values("product_id")
        .annotate(total_score=Sum("score"))
        .order_by("-total_score")[:limit]
    )
    ids = [t["product_id"] for t in top]
    if not ids:
        return []

    products = Product.objects.filter(is_active=True, id__in=ids).select_related(
        "category").prefetch_related("variants", "images")
    pmap = {p.id: p for p in products}
    ordered = [pmap[pid] for pid in ids if pid in pmap]
    return ordered


def get_fallback_newest_products(*, limit=8, exclude_ids=None):
    exclude_ids = set(exclude_ids or [])
    return list(
        Product.objects.filter(is_active=True)
        .exclude(id__in=exclude_ids)
        .select_related("category")
        .prefetch_related("variants", "images")
        .order_by("-created_at")[:limit]
    )


def get_similar_products(
    product: Product,
    limit: int = 8,
    strict_threshold: float = 0.30,
):
    """
    Only return products whose similarity_score > strict_threshold.
    If none meet the threshold → return empty queryset (no fallback noise).
    """

    # 1. Base queryset
    base_qs = Product.objects.filter(is_active=True).exclude(pk=product.pk)

    # 2. Annotate scores
    scored_qs = (
        base_qs
        .annotate(
            name_sim=TrigramSimilarity("name", product.name),
            desc_sim=TrigramSimilarity("description", product.description),
            category_score=Case(
                When(category=product.category, then=Value(1.0)),
                default=Value(0.0),
                output_field=FloatField(),
            ),
        )
        .annotate(
            similarity_score=(
                F("name_sim") * 0.45 +
                F("desc_sim") * 0.35 +
                F("category_score") * 0.20
            )
        )
        .order_by("-similarity_score")
    )

    # 3. Debug log (top 20)
    logger.info("=== Similarity debug for base '%s' (%s) ===",
                product.name, product.id)
    for p in scored_qs[:20]:
        logger.info(
            "  cand=%s (%s) | name_sim=%.4f | desc_sim=%.4f | cat=%.1f | score=%.4f",
            p.name,
            p.id,
            float(getattr(p, "name_sim", 0.0)),
            float(getattr(p, "desc_sim", 0.0)),
            float(getattr(p, "category_score", 0.0)),
            float(getattr(p, "similarity_score", 0.0)),
        )

    # 4. Strict filtering (your requirement)
    filtered = scored_qs.filter(similarity_score__gt=strict_threshold)

    if filtered.exists():
        logger.info(
            "Using STRICT filter (score > %.2f) for '%s'. Returning %d results.",
            strict_threshold,
            product.name,
            filtered.count(),
        )
        return filtered[:limit]

    # 5. Nothing good enough → return empty queryset
    logger.info(
        "No products exceeded similarity_score > %.2f for '%s'. Returning empty.",
        strict_threshold,
        product.name,
    )
    return Product.objects.none()


#  PRO DOG FOOD CALCULATOR (ENERGY + PRODUCT SUGGESTIONS)
DEFAULT_KCAL_PER_100G = 380.0  # fallback when product doesn't have kcal info


def _pro_energy_multiplier(dog: dict, health: dict) -> float:
    """
    energy multiplier based on:
      - age & life stage (puppy / adult / senior)
      - activity level (low / normal / high)
      - neuter status
      - body condition
      - primary goal (e.g. weight control)

    This mirrors the logic style:
    RER * multiplier, with pups and working dogs higher,
    overweight dogs & obese-prone lower, etc.
    """
    age_years = float(dog.get("age_years", 3.0))
    life_stage = dog.get("life_stage", "adult")  # "puppy" / "adult" / "senior"
    activity = dog.get("activity_level", "normal")  # "low" / "normal" / "high"
    neutered = bool(dog.get("neutered", True))
    # underweight/normal/overweight
    body_condition = dog.get("body_condition", "normal")
    primary_goal = health.get("primary_goal")

    # 1. Base multiplier by life stage & age
    if life_stage == "puppy":
        # Roughly aligned with NRC / common raw-feeding rules
        if age_years < 0.33:      # < 4 months
            mult = 3.0
        elif age_years < 0.75:    # 4–9 months
            mult = 2.5
        else:                     # 9–12 months
            mult = 2.0
    elif life_stage == "senior":
        mult = 1.4
    else:  # adult
        # intact dogs usually need slightly more
        mult = 1.8 if not neutered else 1.6

    # 2. Activity level adjustment
    if activity == "low":
        mult *= 0.9
    elif activity == "high":
        mult *= 1.2

    # 3. Body condition & goal adjustment
    if body_condition == "overweight" or primary_goal == "achieve_healthy_weight":
        mult *= 0.8
    elif body_condition == "underweight":
        mult *= 1.1

    # 4. Clamp to a sane physiological range
    mult = max(0.8, min(mult, 4.0))
    return round(mult, 2)


def compute_age_years_and_stage(birth_year: int, birth_month: int):
    today = date.today()
    years = today.year - birth_year + (today.month - birth_month) / 12.0
    if years < 0:
        years = 0.0

    if years < 1.0:
        stage = "puppy"
    elif years <= 7.0:
        stage = "adult"
    else:
        stage = "senior"
    return round(years, 2), stage


def calculate_dog_nutrition_plan(
    dog: dict,
    health: Optional[dict] = None,
    kcal_per_100g: Optional[float] = None,
    meals_per_day: Optional[int] = None,
) -> dict:
    """
    Main calculation:
      - computes RER from weight
      - uses _pro_energy_multiplier to get MER
      - converts kcal → grams/day using kcal_per_100g
      - also returns % of body weight fed per day
    """
    health = health or {}

    age_years, life_stage = compute_age_years_and_stage(
        dog["birth_year"], dog["birth_month"])

    weight_kg = float(dog["weight_kg"])
    rer = 70.0 * (weight_kg ** 0.75)
    dog2 = {**dog, "age_years": age_years, "life_stage": life_stage}
    multiplier = _pro_energy_multiplier(dog2, health)
    daily_kcal = rer * multiplier

    kcal_100g = float(kcal_per_100g or DEFAULT_KCAL_PER_100G)
    grams_per_day = daily_kcal / (kcal_100g / 100.0)
    grams_per_day = math.ceil(grams_per_day)

    if not meals_per_day or meals_per_day < 1:
        meals_per_day = 2
    grams_per_meal = math.ceil(grams_per_day / meals_per_day)

    # % of body weight per day (typically ~2–4% for adults)
    percent_body_weight = round(
        (grams_per_day / (weight_kg * 1000.0)) * 100.0, 2
    )

    dog_summary = {
        "name": dog.get("name"),
        "weight_kg": weight_kg,
        "activity_level": dog.get("activity_level"),
        "body_condition": dog.get("body_condition"),
        "breeds": dog.get("breeds") or [],
        "age_years": age_years,
        "life_stage": life_stage,
    }

    calorie_plan = {
        "rer_kcal": round(rer),
        "multiplier": multiplier,
        "daily_kcal": round(daily_kcal),
        "reasoning": [
            "RER dihitung dengan rumus: 70 × (berat badan kg ^ 0.75).",
            "Multiplier ditentukan berdasarkan beberapa faktor: tahap hidup (life stage), tingkat aktivitas, status steril/neutered, kondisi tubuh, dan tujuan utama (primary goal).",
            "Kebutuhan Kalori Harian dihitung dengan mengalikan RER × multiplier.",
        ],
    }

    feeding_plan = {
        "assumed_food_kcal_per_100g": kcal_100g,
        "grams_per_day": grams_per_day,
        "grams_per_meal": grams_per_meal,
        "meals_per_day": meals_per_day,
        "percent_body_weight": percent_body_weight,
    }

    return {
        "dog_summary": dog_summary,
        "calorie_plan": calorie_plan,
        "feeding_plan": feeding_plan,
    }


GOAL_KEYWORDS = {
    "achieve_healthy_weight": {
        "name": ["weight", "diet", "slim", "light", "berat badan", "rendah kalori", "kontrol berat", "manajemen berat"],
        "desc": ["low fat", "rendah lemak", "kalori terkontrol", "diet"]
    },
    "improve_digestion": {
        "name": ["digest", "digestive", "sensitive", "tummy", "stomach", "pencernaan", "lambung", "perut sensitif"],
        "desc": ["digest", "stomach", "pencernaan", "mudah dicerna", "feses", "BAB", "stool"]
    },
    "reduce_allergic_reaction": {
        "name": ["hypoallergenic", "hipoalergenik", "limited ingredient", "bahan terbatas", "sensitif alergi"],
        "desc": ["alergi", "hipoalergenik", "bahan terbatas"]
    },
    "maintain_puppy_health": {
        "name": ["puppy", "anak anjing", "pertumbuhan", "growth"],
        "desc": ["puppy", "anak anjing", "pertumbuhan"]
    },
    "boost_wellness": {
        "name": ["wellness", "vital", "daily", "harian", "sehat", "imunitas"],
        "desc": ["all life stages", "semua tahap usia", "harian", "vitalitas", "wellness"]
    },
}


def suggest_products_for_dog(
    *,
    primary_goal: str,
    avoid_proteins: Optional[List[str]] = None,
    current_diet: Optional[str] = None,
    fresh_food_type: Optional[str] = None,
    limit: int = 3,
    user: Optional[Any] = None
) -> tuple[List[dict], Optional[float]]:
    """
    NEW professionalized recommender:
      - filters allergens
      - scores intelligently
      - enriches product fields using Formulator-based kcal lookup
      - creates slug, short_description, and detailed reasoning
    """
    avoid_proteins = [p for p in (avoid_proteins or []) if p]

    qs = Product.objects.filter(is_active=True)

    # 1. Filter out avoid proteins by name
    AVOID_SYNONYMS = {
        "ayam": ["ayam", "daging ayam", "chicken"],
        "sapi": ["sapi", "daging sapi", "beef"],
        "ikan": ["ikan", "fish", "salmon", "tuna"],
        "bebek": ["bebek", "duck"],
        "domba": ["domba", "lamb"],
    }
    for protein in avoid_proteins:
        p = (protein or "").lower().strip()
        kws = AVOID_SYNONYMS.get(p, [p])
        for kw in kws:
            qs = qs.exclude(name__icontains=kw)
            qs = qs.exclude(description__icontains=kw)

    candidates = list(qs[:80])
    scored: List[tuple[float, Product]] = []

    for product in candidates:
        name = product.name or ""
        description = product.description or ""
        score = 0.0

        kw = GOAL_KEYWORDS.get(primary_goal, {})

        # goal scoring
        if contains_any(name, kw.get("name", [])):
            score += 3
        if contains_any(description, kw.get("desc", [])):
            score += 2

        # Match current diet (kibble/wet/cooked/raw) → mapping to Indonesian keywords
        if current_diet:
            DIET_SYNONYMS = {
                "kibble": ["kibble", "makanan kering", "kering"],
                "wet": ["wet", "makanan basah", "kaleng", "basah"],
                "cooked": ["cooked", "makanan matang", "matang"],
                "raw": ["raw", "mentah", "raw food"],
            }
            if contains_any(name + " " + description, DIET_SYNONYMS.get(current_diet.lower(), [current_diet])):
                score += 1.5

        # Match fresh food type
        if fresh_food_type == "raw_premium":
            if contains_any(name + " " + description, ["raw", "mentah", "raw premium", "mentah premium"]):
                score += 2
            cat_key = (product.category.key or "").lower() if product.category else ""
            cat_name = (product.category.name or "").lower() if product.category else ""
            if cat_key == "raw" or cat_name == "raw":
                score += 5
        elif fresh_food_type == "dehydrated_premium":
            cat_key = (product.category.key or "").lower() if product.category else ""
            cat_name = (product.category.name or "").lower() if product.category else ""
            if cat_key == "dehydrated" or cat_name == "dehydrated":
                score += 5
            if contains_any(name + " " + description, ["dehydrated", "dehidrasi", "air-dried", "kering angin"]):
                score += 2

        scored.append((score, product))

    # Sort by score DESC, id ASC tie-breaker
    scored.sort(key=lambda t: (-t[0], getattr(t[1], "id", "")))

    selected = [p for s, p in scored if s > 0][:limit]

    enriched: List[dict] = []
    kcal_from_top: Optional[float] = None

    for i, product in enumerate(selected):
        update_recommendation(
            user=user,
            product=product,
            action_type="calculator_recommendation",
        )
        # === NEW: kcal lookup using Formulator data ===
        kcal = estimate_kcal_for_product(product)

        # Save kcal from first suggestion (used for feeding calculation)
        if i == 0:
            kcal_from_top = kcal or DEFAULT_KCAL_PER_100G

        # === NEW: enrich product data ===
        enriched.append(
            {
                "id": product.id,
                "name": product.name,
                "slug": build_slug(product),
                "short_description": build_short_description(product),
                "kcal_per_100g": kcal,
                # Detailed reasoning moved to serializer level because it needs dog_summary
                # but we attach metadata so serializer can generate it
                "raw_product": product,  # pass for reasoning later
            }
        )

    return enriched, kcal_from_top
