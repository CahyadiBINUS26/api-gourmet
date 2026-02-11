from decimal import Decimal
from django.db import transaction
from django.apps import apps

from apps.products.models import Category, Product, ProductVariant, ProductImage, ProductReview
from apps.essentials.models import Recommendation
from apps.products.models import Favorite

# Orders & carts (import via apps.get_model to avoid circular import issues)
Cart = apps.get_model("orders", "Cart")
CartItem = apps.get_model("orders", "CartItem")
Order = apps.get_model("orders", "Order")
Shipment = apps.get_model("orders", "Shipment")


# ⚠️ GLOBAL RESET WARNING
print("\n🚨 WARNING: FULL PRODUCT ECOSYSTEM RESET 🚨")
print("This will DELETE:")
print("- Shipments")
print("- Orders")
print("- Cart & CartItems")
print("- Recommendations")
print("- Favorites")
print("- Product Reviews")
print("- Product Images")
print("- Product Variants")
print("- Products\n")


# 1) HARD RESET (SAFE ORDER)
with transaction.atomic():
    print("🧹 Resetting dependent tables (safe order)...")

    deleted = Shipment.objects.all().delete()
    print(f"  ✅ Shipment deleted: {deleted[0]}")

    deleted = Order.objects.all().delete()
    print(f"  ✅ Order deleted: {deleted[0]}")

    deleted = CartItem.objects.all().delete()
    print(f"  ✅ CartItem deleted: {deleted[0]}")

    deleted = Cart.objects.all().delete()
    print(f"  ✅ Cart deleted: {deleted[0]}")

    deleted = Recommendation.objects.all().delete()
    print(f"  ✅ Recommendation deleted: {deleted[0]}")

    deleted = Favorite.objects.all().delete()
    print(f"  ✅ Favorite deleted: {deleted[0]}")

    deleted = ProductReview.objects.all().delete()
    print(f"  ✅ ProductReview deleted: {deleted[0]}")

    deleted = ProductImage.objects.all().delete()
    print(f"  ✅ ProductImage deleted: {deleted[0]}")

    deleted = ProductVariant.objects.all().delete()
    print(f"  ✅ ProductVariant deleted: {deleted[0]}")

    deleted = Product.objects.all().delete()
    print(f"  ✅ Product deleted: {deleted[0]}")

print("\n✅ All product-related data successfully cleared.\n")


# 2) CATEGORY KEYS (STABLE)
KEY_OVERRIDES = {
    "Resep Sapi": "beef",
    "Resep Ayam": "chicken",
    "Resep Ikan": "fish",
    "Resep Domba": "lamb",
    "Resep Bebek": "duck",
    "Campuran Sayur & Wortel": "veg_mix",
    "Susu & Cemilan Dairy": "milk_dairy",
}

print("🔧 Creating / updating categories...")
for name, key in KEY_OVERRIDES.items():
    cat, created = Category.objects.get_or_create(
        name=name,
        defaults={"key": key},
    )
    if not created and cat.key != key:
        cat.key = key
        cat.save(update_fields=["key"])
    print(f"  ✅ {name} (key='{key}')")


# 3) PRODUCT SEED (INDONESIAN)

# 1) DATA SEED (INDONESIA)
PRODUCT_SEED = {
    "Resep Sapi": [
        {
            "name": "Menu Lengkap Harian Sapi",
            "description": "Menu lengkap berbahan daging sapi untuk anjing dewasa, kaya zat besi dan protein berkualitas untuk kesehatan harian.",
            "variants": [
                {"packaging_size": "250g", "price": 52000, "stock_quantity": 80},
                {"packaging_size": "1kg",  "price": 180000, "stock_quantity": 40},
                {"packaging_size": "3kg",  "price": 480000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Resep Sapi untuk Perut Sensitif",
            "description": "Formula sapi yang lebih lembut dengan karbohidrat mudah dicerna untuk anjing yang suka sapi namun butuh pencernaan yang lebih nyaman.",
            "variants": [
                {"packaging_size": "250g", "price": 55000, "stock_quantity": 60},
                {"packaging_size": "1kg",  "price": 190000, "stock_quantity": 35},
                {"packaging_size": "3kg",  "price": 505000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Menu Sapi Energi Tinggi untuk Anjing Aktif",
            "description": "Resep sapi berenergi tinggi untuk anjing aktif/working dog yang membutuhkan kalori ekstra.",
            "variants": [
                {"packaging_size": "500g", "price": 78000, "stock_quantity": 50},
                {"packaging_size": "1.5kg","price": 235000, "stock_quantity": 25},
                {"packaging_size": "3kg",  "price": 445000, "stock_quantity": 12},
            ],
        },
    ],

    "Resep Ayam": [
        {
            "name": "Menu Ayam & Nasi Klasik",
            "description": "Resep ayam dan nasi yang sederhana, cocok untuk makan harian dan anjing dengan perut sensitif.",
            "variants": [
                {"packaging_size": "250g", "price": 45000, "stock_quantity": 90},
                {"packaging_size": "1kg",  "price": 155000, "stock_quantity": 45},
                {"packaging_size": "3kg",  "price": 405000, "stock_quantity": 22},
            ],
        },
        {
            "name": "Ayam Rendah Kalori untuk Kontrol Berat Badan",
            "description": "Resep ayam dengan kalori lebih rendah untuk membantu mencapai dan menjaga berat badan ideal.",
            "variants": [
                {"packaging_size": "250g", "price": 47000, "stock_quantity": 70},
                {"packaging_size": "1kg",  "price": 165000, "stock_quantity": 35},
                {"packaging_size": "3kg",  "price": 420000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Bites Ayam & Hati Kaya Protein",
            "description": "Potongan ayam dan hati berprotein tinggi, cocok sebagai makanan utama atau reward latihan bernilai tinggi.",
            "variants": [
                {"packaging_size": "200g", "price": 52000, "stock_quantity": 100},
                {"packaging_size": "800g", "price": 175000, "stock_quantity": 40},
                {"packaging_size": "2kg",  "price": 390000, "stock_quantity": 18},
            ],
        },
    ],

    "Resep Ikan": [
        {
            "name": "Resep Salmon untuk Kulit & Bulu",
            "description": "Menu berbasis salmon kaya omega-3 untuk membantu bulu berkilau dan kulit yang sehat.",
            "variants": [
                {"packaging_size": "250g", "price": 60000, "stock_quantity": 70},
                {"packaging_size": "1kg",  "price": 205000, "stock_quantity": 35},
                {"packaging_size": "3kg",  "price": 540000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Ikan Putih untuk Perawatan Pencernaan",
            "description": "Resep ikan putih yang lebih ringan untuk anjing dengan pencernaan sensitif dan feses yang cenderung lembek.",
            "variants": [
                {"packaging_size": "250g", "price": 58000, "stock_quantity": 60},
                {"packaging_size": "1kg",  "price": 198000, "stock_quantity": 30},
                {"packaging_size": "3kg",  "price": 525000, "stock_quantity": 12},
            ],
        },
        {
            "name": "Formula Ikan Laut Hipoalergenik (Single Protein)",
            "description": "Formula ikan laut single-protein untuk anjing dengan alergi terhadap beberapa jenis protein.",
            "variants": [
                {"packaging_size": "250g", "price": 63000, "stock_quantity": 50},
                {"packaging_size": "1kg",  "price": 215000, "stock_quantity": 28},
                {"packaging_size": "3kg",  "price": 560000, "stock_quantity": 10},
            ],
        },
    ],

    "Resep Domba": [
        {
            "name": "Menu Harian Domba & Beras Merah",
            "description": "Resep domba dan beras merah yang seimbang, cocok untuk anjing dewasa dari berbagai ras.",
            "variants": [
                {"packaging_size": "250g", "price": 57000, "stock_quantity": 70},
                {"packaging_size": "1kg",  "price": 198000, "stock_quantity": 35},
                {"packaging_size": "3kg",  "price": 525000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Domba untuk Kulit & Perut Sensitif",
            "description": "Formula berbasis domba untuk anjing dengan kulit sensitif dan masalah pencernaan ringan.",
            "variants": [
                {"packaging_size": "250g", "price": 59000, "stock_quantity": 60},
                {"packaging_size": "1kg",  "price": 205000, "stock_quantity": 30},
                {"packaging_size": "3kg",  "price": 540000, "stock_quantity": 12},
            ],
        },
        {
            "name": "Resep Domba untuk Manajemen Berat Badan",
            "description": "Formula domba yang lebih lean dengan kalori terkontrol untuk program penurunan berat badan.",
            "variants": [
                {"packaging_size": "250g", "price": 60000, "stock_quantity": 55},
                {"packaging_size": "1kg",  "price": 210000, "stock_quantity": 28},
                {"packaging_size": "3kg",  "price": 555000, "stock_quantity": 10},
            ],
        },
    ],

    "Resep Bebek": [
        {
            "name": "Bebek & Ubi (Grain-Free)",
            "description": "Resep bebek tanpa biji-bijian, cocok untuk picky eater dan anjing yang butuh variasi rasa.",
            "variants": [
                {"packaging_size": "250g", "price": 65000, "stock_quantity": 50},
                {"packaging_size": "1kg",  "price": 225000, "stock_quantity": 25},
                {"packaging_size": "3kg",  "price": 580000, "stock_quantity": 10},
            ],
        },
        {
            "name": "Bebek Hipoalergenik (Bahan Terbatas)",
            "description": "Formula bebek dengan bahan terbatas untuk anjing dengan alergi makanan.",
            "variants": [
                {"packaging_size": "250g", "price": 68000, "stock_quantity": 45},
                {"packaging_size": "1kg",  "price": 235000, "stock_quantity": 22},
                {"packaging_size": "3kg",  "price": 595000, "stock_quantity": 9},
            ],
        },
        {
            "name": "Menu Bebek Energi Tinggi untuk Anjing Sangat Aktif",
            "description": "Resep bebek tinggi lemak dan protein untuk anjing yang sangat aktif dan ras performance.",
            "variants": [
                {"packaging_size": "500g", "price": 82000, "stock_quantity": 40},
                {"packaging_size": "1.5kg","price": 255000, "stock_quantity": 20},
                {"packaging_size": "3kg",  "price": 525000, "stock_quantity": 8},
            ],
        },
    ],

    "Campuran Sayur & Wortel": [
        {
            "name": "Campuran Ayam + Sayur & Wortel",
            "description": "Kibble berbahan ayam dengan tambahan wortel dan sayuran untuk dukungan antioksidan.",
            "variants": [
                {"packaging_size": "250g", "price": 48000, "stock_quantity": 80},
                {"packaging_size": "1kg",  "price": 165000, "stock_quantity": 40},
                {"packaging_size": "3kg",  "price": 430000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Blend Sapi + Wortel untuk Pencernaan",
            "description": "Resep sapi dan wortel dengan tambahan serat untuk membantu pencernaan lebih lancar.",
            "variants": [
                {"packaging_size": "250g", "price": 50000, "stock_quantity": 70},
                {"packaging_size": "1kg",  "price": 175000, "stock_quantity": 35},
                {"packaging_size": "3kg",  "price": 455000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Topper Sayur & Wortel Rendah Kalori",
            "description": "Topper sayur dan wortel rendah kalori untuk menambah serat dan variasi pada makanan utama.",
            "variants": [
                {"packaging_size": "150g", "price": 32000, "stock_quantity": 90},
                {"packaging_size": "500g", "price": 88000, "stock_quantity": 45},
                {"packaging_size": "1kg",  "price": 155000, "stock_quantity": 20},
            ],
        },
    ],

    "Susu & Cemilan Dairy": [
        {
            "name": "Susu Kambing Bubuk untuk Anak Anjing",
            "description": "Formula susu kambing bubuk sebagai booster yang lembut untuk anak anjing dan anjing ukuran kecil.",
            "variants": [
                {"packaging_size": "200g", "price": 70000, "stock_quantity": 60},
                {"packaging_size": "600g", "price": 185000, "stock_quantity": 30},
                {"packaging_size": "1.2kg","price": 340000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Bites Yogurt Probiotik untuk Pencernaan",
            "description": "Bites yogurt probiotik untuk mendukung kesehatan pencernaan, bisa sebagai treat atau meal topper.",
            "variants": [
                {"packaging_size": "120g", "price": 45000, "stock_quantity": 90},
                {"packaging_size": "400g", "price": 115000, "stock_quantity": 40},
                {"packaging_size": "900g", "price": 215000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Menu Susu & Oat untuk Malam Hari (Lembut)",
            "description": "Resep susu dan oat yang nyaman sebagai makan malam ringan untuk anjing sensitif atau senior.",
            "variants": [
                {"packaging_size": "250g", "price": 52000, "stock_quantity": 50},
                {"packaging_size": "1kg",  "price": 180000, "stock_quantity": 25},
                {"packaging_size": "2.5kg","price": 365000, "stock_quantity": 10},
            ],
        },
    ],
}

# 4) HELPERS
def parse_weight_from_packaging(size_str: str) -> Decimal:
    if not size_str:
        return Decimal("0")

    s = size_str.lower().strip()
    try:
        if s.endswith("kg"):
            return Decimal(str(int(float(s[:-2]) * 1000)))
        if s.endswith("g"):
            return Decimal(str(int(float(s[:-1]))))
    except Exception:
        pass

    print(f"⚠️ Unknown packaging size: {size_str}")
    return Decimal("0")


# 5) SEED EXECUTION
created_products = 0
created_variants = 0

with transaction.atomic():
    for category_name, products in PRODUCT_SEED.items():
        category = Category.objects.filter(name=category_name).first()
        if not category:
            print(f"⚠️ Category not found, skipped: {category_name}")
            continue

        print(f"\n📦 Seeding: {category_name}")

        for pdata in products:
            product = Product.objects.create(
                name=pdata["name"],
                description=pdata["description"],
                category=category,
                is_active=True,
            )
            created_products += 1

            variants = []
            for v in pdata["variants"]:
                variants.append(
                    ProductVariant(
                        product=product,
                        packaging_size=v["packaging_size"],
                        price=Decimal(str(v["price"])),
                        stock_quantity=v["stock_quantity"],
                        weight=parse_weight_from_packaging(v["packaging_size"]),
                    )
                )

            ProductVariant.objects.bulk_create(variants)
            created_variants += len(variants)

            print(f"  ✅ {product.id} – {product.name} ({len(variants)} varian)")

print("\n🎉 SEED COMPLETED SUCCESSFULLY")
print(f"📊 Products created : {created_products}")
print(f"📦 Variants created : {created_variants}")

# Run with:
# python manage.py shell < df/indo_seed_products.py