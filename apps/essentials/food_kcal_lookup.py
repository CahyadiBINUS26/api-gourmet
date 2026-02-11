from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
from apps.essentials.text_match import contains_any, normalize_text


@dataclass(frozen=True)
class KcalProfile:
    kcal_per_100g: float
    source_name: str  # e.g. "Raw Beef, average"
    note: str         # free text for debugging / docs


# (averages of beef rows, chicken rows, etc.). From the excel
FOOD_KCAL_TABLE = {
    # Meat - Beef
    "beef": KcalProfile(
        kcal_per_100g=250.0,
        source_name="Beef (mixed cuts, raw, avg)",
        note="Average of multiple beef entries in Food Data sheet",
    ),
    "beef_liver": KcalProfile(
        kcal_per_100g=135.0,
        source_name="Raw Beef Liver",
        note="Raw beef liver",
    ),
    "beef_kidney": KcalProfile(
        kcal_per_100g=99.0,
        source_name="Raw Beef Kidney",
        note="Raw beef kidney",
    ),
    "beef_heart": KcalProfile(
        kcal_per_100g=105.0,
        source_name="Raw Beef Heart",
        note="Raw beef heart",
    ),
    "beef_tongue": KcalProfile(
        kcal_per_100g=224.0,
        source_name="Raw Beef Tongue",
        note="Raw beef tongue",
    ),
    "beef_lung": KcalProfile(
        kcal_per_100g=92.0,
        source_name="Raw Beef Lungs",
        note="Raw beef lungs",
    ),
    "beef_brain": KcalProfile(
        kcal_per_100g=143.0,
        source_name="Raw Beef Brain",
        note="Raw beef brain",
    ),
    "beef_spleen": KcalProfile(
        kcal_per_100g=105.0,
        source_name="Raw Beef Spleen",
        note="Raw beef spleen",
    ),
    "beef_pancreas": KcalProfile(
        kcal_per_100g=235.0,
        source_name="Raw Beef Pancreas",
        note="Raw beef pancreas",
    ),
    "green_tripe": KcalProfile(
        kcal_per_100g=164.5,
        source_name="Raw Green Tripe, Beef",
        note="Raw green tripe from beef",
    ),
    
    # Meat - Chicken
    "chicken": KcalProfile(
        kcal_per_100g=188.0,
        source_name="Chicken (mixed cuts, raw, avg)",
        note="Average of multiple chicken entries",
    ),
    "chicken_liver": KcalProfile(
        kcal_per_100g=119.0,
        source_name="Raw Chicken Liver",
        note="Raw chicken liver",
    ),
    "chicken_heart": KcalProfile(
        kcal_per_100g=153.0,
        source_name="Raw Chicken Heart",
        note="Raw chicken heart",
    ),
    "chicken_gizzard": KcalProfile(
        kcal_per_100g=94.0,
        source_name="Raw chicken gizzards",
        note="Raw chicken gizzards",
    ),
    "chicken_breast": KcalProfile(
        kcal_per_100g=120.0,
        source_name="Raw chicken breast, meat only",
        note="Raw chicken breast without skin",
    ),
    "chicken_thigh": KcalProfile(
        kcal_per_100g=121.0,
        source_name="Raw Chicken Thigh, Meat Only",
        note="Raw chicken thigh meat",
    ),
    "chicken_feet": KcalProfile(
        kcal_per_100g=215.0,
        source_name="Raw chicken feet",
        note="Raw chicken feet",
    ),
    "chicken_neck": KcalProfile(
        kcal_per_100g=164.0,
        source_name="Raw Chicken Neck, Meat and Bone",
        note="Raw chicken neck with bone",
    ),
    
    # Meat - Turkey
    "turkey": KcalProfile(
        kcal_per_100g=128.0,
        source_name="Raw Turkey Liver",
        note="Raw turkey parts average",
    ),
    "turkey_liver": KcalProfile(
        kcal_per_100g=128.0,
        source_name="Raw Turkey Liver",
        note="Raw turkey liver",
    ),
    "turkey_heart": KcalProfile(
        kcal_per_100g=140.0,
        source_name="Raw Turkey Heart",
        note="Raw turkey heart",
    ),
    "turkey_breast": KcalProfile(
        kcal_per_100g=114.0,
        source_name="Raw Turkey, retail parts, breast, meat only",
        note="Raw turkey breast",
    ),
    "turkey_thigh": KcalProfile(
        kcal_per_100g=116.0,
        source_name="Raw Turkey, retail parts, thigh, meat only",
        note="Raw turkey thigh",
    ),
    
    # Meat - Duck
    "duck": KcalProfile(
        kcal_per_100g=181.0,
        source_name="Duck (raw, avg)",
        note="Average of duck entries",
    ),
    "duck_liver": KcalProfile(
        kcal_per_100g=136.0,
        source_name="Raw Duck Liver",
        note="Raw duck liver",
    ),
    "duck_heart": KcalProfile(
        kcal_per_100g=175.0,
        source_name="Raw duck heart, domesticated",
        note="Raw duck heart",
    ),
    "duck_gizzard": KcalProfile(
        kcal_per_100g=107.0,
        source_name="Raw duck gizzard, domesticated",
        note="Raw duck gizzard",
    ),
    "duck_feet": KcalProfile(
        kcal_per_100g=215.0,
        source_name="Raw duck feet",
        note="Raw duck feet",
    ),
    
    # Meat - Lamb
    "lamb": KcalProfile(
        kcal_per_100g=190.0,
        source_name="Lamb (mixed cuts, raw, avg)",
        note="Average of lamb entries",
    ),
    "lamb_liver": KcalProfile(
        kcal_per_100g=139.0,
        source_name="Raw Lamb Liver",
        note="Raw lamb liver",
    ),
    "lamb_kidney": KcalProfile(
        kcal_per_100g=84.0,
        source_name="Raw Lamb Kidney",
        note="Raw lamb kidney",
    ),
    "lamb_heart": KcalProfile(
        kcal_per_100g=105.0,
        source_name="Raw Lamb Heart",
        note="Raw lamb heart",
    ),
    "lamb_tongue": KcalProfile(
        kcal_per_100g=222.0,
        source_name="Raw lamb tongue",
        note="Raw lamb tongue",
    ),
    
    # Meat - Pork
    "pork": KcalProfile(
        kcal_per_100g=200.0,
        source_name="Pork (mixed cuts, raw, avg)",
        note="Average of pork entries",
    ),
    "pork_liver": KcalProfile(
        kcal_per_100g=134.0,
        source_name="Raw Pork Liver",
        note="Raw pork liver",
    ),
    "pork_kidney": KcalProfile(
        kcal_per_100g=100.0,
        source_name="Raw Pork Kidney",
        note="Raw pork kidney",
    ),
    "pork_heart": KcalProfile(
        kcal_per_100g=118.0,
        source_name="Raw Pork Heart",
        note="Raw pork heart",
    ),
    "pork_tongue": KcalProfile(
        kcal_per_100g=225.0,
        source_name="Raw Pork Tongue",
        note="Raw pork tongue",
    ),
    "pork_lung": KcalProfile(
        kcal_per_100g=85.0,
        source_name="Raw pork lungs",
        note="Raw pork lungs",
    ),
    
    # Meat - Other
    "rabbit": KcalProfile(
        kcal_per_100g=114.0,
        source_name="Raw rabbit meat",
        note="Raw rabbit meat",
    ),
    "rabbit_liver": KcalProfile(
        kcal_per_100g=134.0,
        source_name="Raw rabbit liver",
        note="Raw rabbit liver",
    ),
    "goat": KcalProfile(
        kcal_per_100g=109.0,
        source_name="Raw goat meat",
        note="Raw goat meat",
    ),
    "venison": KcalProfile(
        kcal_per_100g=120.0,
        source_name="Raw Game Meat, deer",
        note="Raw deer/venison meat",
    ),
    "bison": KcalProfile(
        kcal_per_100g=109.0,
        source_name="Raw Game Meat, bison, separable lean only",
        note="Raw bison meat",
    ),
    "elk": KcalProfile(
        kcal_per_100g=111.0,
        source_name="Raw Game Meat, elk",
        note="Raw elk meat",
    ),
    "quail": KcalProfile(
        kcal_per_100g=134.0,
        source_name="Raw quail meat only",
        note="Raw quail meat",
    ),
    "pheasant": KcalProfile(
        kcal_per_100g=133.0,
        source_name="Raw pheasant meat only",
        note="Raw pheasant meat",
    ),
    
    # Fish & Seafood
    "fish": KcalProfile(
        kcal_per_100g=163.0,
        source_name="Mixed fish (white + oily, raw, avg)",
        note="Average of fish entries",
    ),
    "salmon": KcalProfile(
        kcal_per_100g=208.0,
        source_name="Raw Atlantic Salmon Fillet (Farmed)",
        note="Raw Atlantic salmon",
    ),
    "mackerel": KcalProfile(
        kcal_per_100g=205.0,
        source_name="Raw Atlantic Mackerel",
        note="Raw Atlantic mackerel",
    ),
    "sardine": KcalProfile(
        kcal_per_100g=84.0,
        source_name="Raw sardines, whole",
        note="Raw whole sardines",
    ),
    "cod": KcalProfile(
        kcal_per_100g=82.0,
        source_name="Raw Atlantic Cod",
        note="Raw Atlantic cod",
    ),
    "herring": KcalProfile(
        kcal_per_100g=158.0,
        source_name="Raw Atlantic Herring",
        note="Raw Atlantic herring",
    ),
    "anchovy": KcalProfile(
        kcal_per_100g=131.0,
        source_name="Raw European Anchovy",
        note="Raw European anchovy",
    ),
    "mussel": KcalProfile(
        kcal_per_100g=102.1,
        source_name="Green Mussel, Boiled, NZ",
        note="Boiled green mussel",
    ),
    "oyster": KcalProfile(
        kcal_per_100g=68.0,
        source_name="Canned oysters",
        note="Canned oysters",
    ),
    "krill": KcalProfile(
        kcal_per_100g=94.0,
        source_name="Krill",
        note="Raw krill",
    ),
    "squid": KcalProfile(
        kcal_per_100g=92.0,
        source_name="Raw squid, mixed species",
        note="Raw squid",
    ),
    
    # Vegetables
    "carrot": KcalProfile(
        kcal_per_100g=35.0,
        source_name="Carrot, raw",
        note="Directly from 'Carrot, raw' row",
    ),
    "spinach": KcalProfile(
        kcal_per_100g=23.0,
        source_name="Spinach, Raw",
        note="Raw spinach",
    ),
    "kale": KcalProfile(
        kcal_per_100g=35.0,
        source_name="Kale, Raw",
        note="Raw kale",
    ),
    "broccoli": KcalProfile(
        kcal_per_100g=34.0,
        source_name="Broccoli, raw",
        note="Raw broccoli",
    ),
    "sweet_potato": KcalProfile(
        kcal_per_100g=76.0,
        source_name="Sweet Potato, Cooked, Boiled, Without Skin",
        note="Cooked sweet potato",
    ),
    "pumpkin": KcalProfile(
        kcal_per_100g=20.0,
        source_name="Pumpkin, cooked, boiled, drained, without salt",
        note="Cooked pumpkin",
    ),
    "zucchini": KcalProfile(
        kcal_per_100g=15.0,
        source_name="Squash, summer, zucchini, includes skin, cooked, boiled, drained, without salt",
        note="Cooked zucchini",
    ),
    "green_beans": KcalProfile(
        kcal_per_100g=31.0,
        source_name="Green Beans, Snap, Raw",
        note="Raw green beans",
    ),
    "beet": KcalProfile(
        kcal_per_100g=43.0,
        source_name="Beets, Raw",
        note="Raw beets",
    ),
    "cucumber": KcalProfile(
        kcal_per_100g=15.0,
        source_name="Cucumber with Peel, Raw",
        note="Raw cucumber with peel",
    ),
    "celery": KcalProfile(
        kcal_per_100g=14.0,
        source_name="Celery, raw",
        note="Raw celery",
    ),
    "cauliflower": KcalProfile(
        kcal_per_100g=25.0,
        source_name="Cauliflower, raw",
        note="Raw cauliflower",
    ),
    "bell_pepper": KcalProfile(
        kcal_per_100g=20.0,
        source_name="Peppers, sweet, green, raw",
        note="Raw bell pepper",
    ),
    "bok_choy": KcalProfile(
        kcal_per_100g=12.0,
        source_name="Bok Choy (Whole)",
        note="Raw bok choy",
    ),
    "veg_mix": KcalProfile(
        kcal_per_100g=80.0,
        source_name="Vegetable & carrot mix, estimated",
        note="Carrot + low-starch veg mixture, estimated from Food Data",
    ),
    
    # Fruits
    "blueberry": KcalProfile(
        kcal_per_100g=57.0,
        source_name="Blueberries",
        note="Raw blueberries",
    ),
    "strawberry": KcalProfile(
        kcal_per_100g=35.0,
        source_name="Strawberries, raw",
        note="Raw strawberries",
    ),
    "blackberry": KcalProfile(
        kcal_per_100g=43.0,
        source_name="Blackberries, raw",
        note="Raw blackberries",
    ),
    "cranberry": KcalProfile(
        kcal_per_100g=46.0,
        source_name="Cranberries, raw",
        note="Raw cranberries",
    ),
    "apple": KcalProfile(
        kcal_per_100g=52.0,
        source_name="Apple",
        note="Raw apple",
    ),
    "banana": KcalProfile(
        kcal_per_100g=89.0,
        source_name="Bananas, raw",
        note="Raw banana",
    ),
    "pumpkin_puree": KcalProfile(
        kcal_per_100g=34.0,
        source_name="Pumpkin, canned, without salt",
        note="Canned pumpkin puree",
    ),
    
    # Dairy & Eggs
    "goat_milk": KcalProfile(
        kcal_per_100g=70.0,
        source_name="Goat milk, whole",
        note="From goat milk entries",
    ),
    "yogurt": KcalProfile(
        kcal_per_100g=85.0,
        source_name="Plain yogurt",
        note="From yogurt entries",
    ),
    "kefir": KcalProfile(
        kcal_per_100g=43.0,
        source_name="Plain kefir",
        note="Plain kefir",
    ),
    "cottage_cheese": KcalProfile(
        kcal_per_100g=98.0,
        source_name="Cottage cheese",
        note="Cottage cheese",
    ),
    "goat_cheese": KcalProfile(
        kcal_per_100g=264.0,
        source_name="Goat cheese",
        note="Goat cheese",
    ),
    "egg": KcalProfile(
        kcal_per_100g=143.0,
        source_name="Chicken egg, whole, raw, fresh",
        note="Raw chicken egg",
    ),
    "egg_yolk": KcalProfile(
        kcal_per_100g=322.0,
        source_name="Raw Egg Yolk",
        note="Raw egg yolk",
    ),
    
    # Grains & Seeds
    "oat": KcalProfile(
        kcal_per_100g=389.0,
        source_name="Oats, dry",
        note="From oat / oatmeal entries",
    ),
    "quinoa": KcalProfile(
        kcal_per_100g=120.0,
        source_name="Quinoa, cooked",
        note="Cooked quinoa",
    ),
    "rice": KcalProfile(
        kcal_per_100g=123.0,
        source_name="Rice, brown, long-grain, cooked",
        note="Cooked brown rice",
    ),
    "flaxseed": KcalProfile(
        kcal_per_100g=534.0,
        source_name="Flaxseeds",
        note="Whole flaxseeds",
    ),
    "chia": KcalProfile(
        kcal_per_100g=486.0,
        source_name="Seeds, chia seeds, dried",
        note="Dried chia seeds",
    ),
    "pumpkin_seed": KcalProfile(
        kcal_per_100g=559.0,
        source_name="Pumpkin Seeds (soaked and ground)",
        note="Pumpkin seeds",
    ),
    "sunflower_seed": KcalProfile(
        kcal_per_100g=584.0,
        source_name="Sunflower Seeds (soaked and ground)",
        note="Sunflower seeds",
    ),
    "hemp_heart": KcalProfile(
        kcal_per_100g=533.0,
        source_name="Hemp Hearts",
        note="Hemp hearts",
    ),
    
    # Nuts
    "almond": KcalProfile(
        kcal_per_100g=579.0,
        source_name="Nuts, Almonds",
        note="Raw almonds",
    ),
    "cashew": KcalProfile(
        kcal_per_100g=553.0,
        source_name="Nuts, cashew nuts, raw",
        note="Raw cashews",
    ),
    "peanut": KcalProfile(
        kcal_per_100g=567.0,
        source_name="Peanuts, all types, raw",
        note="Raw peanuts",
    ),
    
    # Supplements & Extras
    "nutritional_yeast": KcalProfile(
        kcal_per_100g=320.0,
        source_name="Nutritional yeast (estimated)",
        note="Nutritional yeast flakes",
    ),
    "spirulina": KcalProfile(
        kcal_per_100g=290.0,
        source_name="Spirulina (estimated)",
        note="Spirulina powder",
    ),
    "kelp": KcalProfile(
        kcal_per_100g=43.0,
        source_name="Kelp seaweed",
        note="Dried kelp",
    ),
    "bee_pollen": KcalProfile(
        kcal_per_100g=320.0,
        source_name="BEE POLLEN",
        note="Bee pollen",
    ),
    "turmeric": KcalProfile(
        kcal_per_100g=312.0,
        source_name="Spices, turmeric, ground",
        note="Ground turmeric",
    ),
}

PROTEIN_SYNONYMS = {
    # Meat - Beef
    "beef": ["beef", "sapi", "daging sapi"],
    "beef_liver": ["beef liver", "hati sapi", "liver sapi"],
    "beef_kidney": ["beef kidney", "ginjal sapi", "kidney sapi"],
    "beef_heart": ["beef heart", "jantung sapi", "heart sapi"],
    "beef_tongue": ["beef tongue", "lidah sapi", "tongue sapi"],
    "beef_lung": ["beef lung", "paru sapi", "lung sapi"],
    "beef_brain": ["beef brain", "otak sapi", "brain sapi"],
    "beef_spleen": ["beef spleen", "limpa sapi", "spleen sapi"],
    "beef_pancreas": ["beef pancreas", "pankreas sapi", "pancreas sapi"],
    "green_tripe": ["green tripe", "tripe", "babat", "perut sapi"],
    
    # Meat - Chicken
    "chicken": ["chicken", "ayam", "daging ayam"],
    "chicken_liver": ["chicken liver", "hati ayam", "liver ayam"],
    "chicken_heart": ["chicken heart", "jantung ayam", "heart ayam"],
    "chicken_gizzard": ["chicken gizzard", "ampela ayam", "gizzard ayam", "rempelo"],
    "chicken_breast": ["chicken breast", "dada ayam", "breast ayam"],
    "chicken_thigh": ["chicken thigh", "paha ayam", "thigh ayam"],
    "chicken_feet": ["chicken feet", "ceker ayam", "feet ayam"],
    "chicken_neck": ["chicken neck", "leher ayam", "neck ayam"],
    
    # Meat - Turkey
    "turkey": ["turkey", "kalkun", "daging kalkun"],
    "turkey_liver": ["turkey liver", "hati kalkun", "liver kalkun"],
    "turkey_heart": ["turkey heart", "jantung kalkun", "heart kalkun"],
    "turkey_breast": ["turkey breast", "dada kalkun", "breast kalkun"],
    "turkey_thigh": ["turkey thigh", "paha kalkun", "thigh kalkun"],
    
    # Meat - Duck
    "duck": ["duck", "bebek", "daging bebek"],
    "duck_liver": ["duck liver", "hati bebek", "liver bebek"],
    "duck_heart": ["duck heart", "jantung bebek", "heart bebek"],
    "duck_gizzard": ["duck gizzard", "ampela bebek", "gizzard bebek"],
    "duck_feet": ["duck feet", "ceker bebek", "feet bebek"],
    
    # Meat - Lamb
    "lamb": ["lamb", "domba", "kambing", "daging domba"],
    "lamb_liver": ["lamb liver", "hati domba", "liver domba", "hati kambing"],
    "lamb_kidney": ["lamb kidney", "ginjal domba", "kidney domba"],
    "lamb_heart": ["lamb heart", "jantung domba", "heart domba"],
    "lamb_tongue": ["lamb tongue", "lidah domba", "tongue domba"],
    
    # Meat - Pork
    "pork": ["pork", "babi", "daging babi"],
    "pork_liver": ["pork liver", "hati babi", "liver babi"],
    "pork_kidney": ["pork kidney", "ginjal babi", "kidney babi"],
    "pork_heart": ["pork heart", "jantung babi", "heart babi"],
    "pork_tongue": ["pork tongue", "lidah babi", "tongue babi"],
    "pork_lung": ["pork lung", "paru babi", "lung babi"],
    
    # Meat - Other
    "rabbit": ["rabbit", "kelinci", "daging kelinci"],
    "rabbit_liver": ["rabbit liver", "hati kelinci", "liver kelinci"],
    "goat": ["goat", "kambing", "daging kambing"],
    "venison": ["venison", "deer", "rusa", "daging rusa"],
    "bison": ["bison", "kerbau", "buffalo"],
    "elk": ["elk", "rusa besar"],
    "quail": ["quail", "puyuh", "burung puyuh"],
    "pheasant": ["pheasant", "ayam hutan"],
    
    # Fish & Seafood
    "fish": ["fish", "ikan", "laut", "seafood", "ikan laut"],
    "salmon": ["salmon", "ikan salmon"],
    "mackerel": ["mackerel", "ikan kembung", "kembung"],
    "sardine": ["sardine", "sarden", "ikan sarden"],
    "cod": ["cod", "ikan kod"],
    "herring": ["herring", "ikan haring"],
    "anchovy": ["anchovy", "ikan teri", "teri"],
    "mussel": ["mussel", "kerang", "kerang hijau"],
    "oyster": ["oyster", "tiram"],
    "krill": ["krill", "udang kecil"],
    "squid": ["squid", "cumi", "cumi-cumi"],
    
    # Vegetables
    "carrot": ["carrot", "wortel"],
    "spinach": ["spinach", "bayam"],
    "kale": ["kale", "kale hijau"],
    "broccoli": ["broccoli", "brokoli"],
    "sweet_potato": ["sweet potato", "ubi jalar", "ubi manis"],
    "pumpkin": ["pumpkin", "labu", "labu kuning"],
    "zucchini": ["zucchini", "zukini"],
    "green_beans": ["green beans", "buncis"],
    "beet": ["beet", "bit", "buah bit"],
    "cucumber": ["cucumber", "timun", "mentimun"],
    "celery": ["celery", "seledri"],
    "cauliflower": ["cauliflower", "kembang kol"],
    "bell_pepper": ["bell pepper", "paprika", "cabai manis"],
    "bok_choy": ["bok choy", "sawi", "sawi hijau"],
    "veg_mix": ["veggie", "vegetable", "sayur", "sayuran", "mix sayur", "campuran sayur"],
    
    # Fruits
    "blueberry": ["blueberry", "bluberi", "beri biru"],
    "strawberry": ["strawberry", "stroberi", "arbei"],
    "blackberry": ["blackberry", "beri hitam"],
    "cranberry": ["cranberry", "kranberi"],
    "apple": ["apple", "apel"],
    "banana": ["banana", "pisang"],
    "pumpkin_puree": ["pumpkin puree", "pure labu", "labu tumbuk"],
    
    # Dairy & Eggs
    "goat_milk": ["goat milk", "susu kambing"],
    "yogurt": ["yogurt", "yoghurt", "yogurt probiotik", "probiotik"],
    "kefir": ["kefir", "susu kefir"],
    "cottage_cheese": ["cottage cheese", "keju cottage"],
    "goat_cheese": ["goat cheese", "keju kambing"],
    "egg": ["egg", "telur", "telur ayam"],
    "egg_yolk": ["egg yolk", "kuning telur"],
    
    # Grains & Seeds
    "oat": ["oat", "oatmeal", "havermut", "gandum"],
    "quinoa": ["quinoa", "kinoa"],
    "rice": ["rice", "beras", "nasi"],
    "flaxseed": ["flaxseed", "biji rami"],
    "chia": ["chia", "biji chia"],
    "pumpkin_seed": ["pumpkin seed", "biji labu"],
    "sunflower_seed": ["sunflower seed", "biji bunga matahari", "kwaci"],
    "hemp_heart": ["hemp heart", "hemp seed", "biji hemp"],
    
    # Nuts
    "almond": ["almond", "kacang almond"],
    "cashew": ["cashew", "kacang mete", "mete"],
    "peanut": ["peanut", "kacang tanah"],
    
    # Supplements & Extras
    "nutritional_yeast": ["nutritional yeast", "ragi nutrisi", "yeast"],
    "spirulina": ["spirulina", "ganggang spirulina"],
    "kelp": ["kelp", "rumput laut", "seaweed"],
    "bee_pollen": ["bee pollen", "serbuk sari lebah", "pollen"],
    "turmeric": ["turmeric", "kunyit"],
}


def estimate_kcal_for_product(product) -> Optional[float]:
    """
    Rough kcal/100g estimate based on the product's category key or name.
    Uses FOOD_KCAL_TABLE values derived from the Formulator 'Food Data' sheet.
    """
    key = ""
    if getattr(product, "category", None) and getattr(product.category, "key", None):
        key = product.category.key.lower().strip()

    name = (product.name or "")
    desc = (getattr(product, "description", "") or "")

    # Priority: explicit category key (stable)
    if key in FOOD_KCAL_TABLE:
        return FOOD_KCAL_TABLE[key].kcal_per_100g

    # Fallback: keyword matching in name+desc (less stable)
    hay = f"{name} {desc}"
    for canonical, kws in PROTEIN_SYNONYMS.items():
        if canonical in FOOD_KCAL_TABLE and contains_any(hay, kws):
            return FOOD_KCAL_TABLE[canonical].kcal_per_100g

    return None