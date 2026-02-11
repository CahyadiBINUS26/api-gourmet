from django.utils.text import slugify
from apps.essentials.text_match import contains_any


def build_slug(product) -> str:
    """
    URL-friendly slug, without adding the ID.
    Frontend can do `/product/details/{slug}-{id}` like your ProductListSerializer.
    """
    return slugify(product.name or "")


def build_short_description(product, max_len: int = 160) -> str:
    """
    Short teaser for cards: first sentence or truncated description.
    """
    desc = (product.description or "").strip()
    if not desc:
        return ""

    # Prefer first sentence if it's short enough
    for sep in [". ", "! ", "? "]:
        if sep in desc:
            first_sentence = desc.split(sep, 1)[0]
            if len(first_sentence) <= max_len:
                return first_sentence.strip()

    # Otherwise truncate
    if len(desc) > max_len:
        return desc[: max_len - 3].rstrip() + "..."
    return desc


def human_goal(primary_goal: str) -> str:
    mapping = {
        "maintain_puppy_health": "mendukung pertumbuhan sehat anjing",
        "achieve_healthy_weight": "mencapai dan menjaga berat badan ideal",
        "eliminate_picky_eating": "membantu anjing yang picky eater agar nafsu makan lebih baik",
        "reduce_allergic_reaction": "mengurangi gatal dan reaksi alergi",
        "improve_digestion": "mendukung pencernaan dan kualitas feses yang lebih baik",
        "boost_wellness": "mendukung kesehatan harian dan vitalitas secara menyeluruh",
    }
    return mapping.get(primary_goal, primary_goal.replace("_", " "))


def extract_functional_tags(product_name: str) -> list[str]:
    tags = []
    name = product_name or ""

    if contains_any(name, ["digestive", "digest", "pencernaan", "lambung", "perut sensitif", "sensitive stomach"]):
        tags.append("ramah pencernaan dan mudah dicerna")

    if contains_any(name, ["weight", "diet", "slim", "light", "berat badan", "rendah kalori", "weight management"]):
        tags.append("formula lebih ringan untuk kontrol berat badan")

    if contains_any(name, ["hypoallergenic", "hipoalergenik", "limited ingredient", "bahan terbatas"]):
        tags.append("formula bahan terbatas untuk anjing rentan alergi")

    if contains_any(name, ["performance", "energy", "power", "energi tinggi", "aktif", "high energy"]):
        tags.append("resep berenergi lebih tinggi untuk anjing aktif")

    if contains_any(name, ["puppy", "anak anjing"]):
        tags.append("cocok untuk anak anjing dan anjing muda")

    if contains_any(name, ["senior", "lansia", "gentle", "sensitif", "evening"]):
        tags.append("opsi yang lebih lembut untuk anjing senior atau sensitif")

    if contains_any(name, ["carrot", "wortel", "veggie", "sayur", "serat", "fibre"]):
        tags.append("tambahan sayur/serat untuk kualitas feses")

    if contains_any(name, ["milk", "susu", "yogurt", "yoghurt", "probiotik"]):
        tags.append("dukungan pencernaan berbasis susu/probiotik")

    return tags


def build_general_reasoning(dog_summary: dict, primary_goal: str, avoid_ingredients: list[str]) -> dict:
    """
    Build general reasoning object yang sama untuk semua produk.
    Returns dict dengan structure: {"general_reasons": [...], "profile": {...}}
    """
    reasons: list[str] = []

    # 1) Goal match
    reasons.append(
        f"Diformulasikan untuk membantu {human_goal(primary_goal)}.")

    # 2) Life stage & condition match
    life_stage = dog_summary.get("life_stage")
    activity = dog_summary.get("activity_level")
    body_condition = dog_summary.get("body_condition")

    if life_stage:
        reasons.append(
            f"Cocok untuk anjing pada tahap hidup (life stage): {life_stage}.")
    if activity:
        reasons.append(f"Disesuaikan untuk tingkat aktivitas: {activity}.")
    if body_condition == "overweight":
        reasons.append(
            "Mendukung pola makan terkontrol untuk membantu pengelolaan berat badan.")
    elif body_condition == "underweight":
        reasons.append(
            "Dapat membantu kenaikan berat badan secara bertahap dan sehat.")

    # 3) Allergens / avoid list
    if avoid_ingredients:
        reasons.append("Menghindari bahan yang kamu pilih: " +
                       ", ".join(sorted(set(avoid_ingredients))) + ".")
    else:
        reasons.append(
            "Tidak ada konflik dengan daftar bahan yang kamu hindari.")

    return {
        "general_reasons": reasons,
        "profile": {
            "primary_goal": primary_goal,
            "life_stage": life_stage,
            "activity_level": activity,
            "body_condition": body_condition,
            "avoid_ingredients": avoid_ingredients or [],
        }
    }


def build_product_specific_reasoning(product) -> list[str]:
    """
    Build product-specific reasoning berdasarkan functional tags dari nama produk.
    """
    reasons = []
    for t in extract_functional_tags(product.name or ""):
        reasons.append(t.capitalize() + ".")
    return reasons


def build_reasoning_list(product, dog_summary: dict, primary_goal: str, avoid_ingredients: list[str]) -> list[str]:
    """
    Legacy function untuk backward compatibility.
    Menggabungkan general reasoning + product specific reasoning.
    """
    general = build_general_reasoning(
        dog_summary, primary_goal, avoid_ingredients)
    product_specific = build_product_specific_reasoning(product)

    all_reasons = general["general_reasons"] + product_specific

    # Deduplicate, keep order
    seen = set()
    deduped = []
    for r in all_reasons:
        if r not in seen:
            deduped.append(r)
            seen.add(r)
    return deduped
