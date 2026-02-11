from decimal import Decimal
from django.core.management.base import BaseCommand
from apps.products.models import Category, Product, ProductVariant, ProductImage
import random


# Daftar gambar produk tersedia
AVAILABLE_IMAGES = [
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/Natures-Recipe-Chicken-Sweet-Potato-Pumpkin-Grain-Free-Dry-Dog-Food-24LB-1024x1024.png",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/download%20%281%29.jfif",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/download.jfif",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/images%20%281%29.jfif",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/images%20%282%29.jfif",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/images%20%283%29.jfif",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/images.jfif",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/istockphoto-1421228365-612x612.jpg",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/Property%201%3Dchicken.png",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/Property%201%3Dduck.png",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/Property%201%3Djerky.png",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/Property%201%3Dlamb.png",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/Property%201%3Dsalmon.png",
    "https://pooch-gourmet-1379360415.cos.ap-jakarta.myqcloud.com/products/Property%201%3Dsardine.png",
]

# Products & variants grouped by category NAME
PRODUCT_SEED = {
    "Gently Cooked": [
        {
            "name": "Ayam Kukus Lembut Premium",
            "description": "Makanan anjing dengan ayam yang dimasak perlahan untuk mempertahankan nutrisi maksimal. Kaya protein dan mudah dicerna untuk anjing dewasa.",
            "variants": [
                {"packaging_size": "250g", "price": 52000, "stock_quantity": 85},
                {"packaging_size": "1kg",  "price": 185000, "stock_quantity": 45},
                {"packaging_size": "3kg",  "price": 495000, "stock_quantity": 22},
            ],
        },
        {
            "name": "Sapi Panggang Lezat",
            "description": "Daging sapi berkualitas tinggi yang dipanggang sempurna dengan sayuran segar. Sempurna untuk anjing yang membutuhkan energi ekstra.",
            "variants": [
                {"packaging_size": "250g", "price": 58000, "stock_quantity": 75},
                {"packaging_size": "1kg",  "price": 198000, "stock_quantity": 40},
                {"packaging_size": "3kg",  "price": 525000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Salmon Kukus Premium",
            "description": "Salmon pilihan yang dikukus lembut, kaya omega-3 untuk kesehatan kulit dan bulu anjing kesayangan Anda.",
            "variants": [
                {"packaging_size": "250g", "price": 65000, "stock_quantity": 70},
                {"packaging_size": "1kg",  "price": 225000, "stock_quantity": 35},
                {"packaging_size": "3kg",  "price": 590000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Bebek Rebus Organik",
            "description": "Bebek organik yang direbus dengan sempurna, cocok untuk anjing dengan perut sensitif dan alergi makanan.",
            "variants": [
                {"packaging_size": "250g", "price": 68000, "stock_quantity": 60},
                {"packaging_size": "1kg",  "price": 235000, "stock_quantity": 30},
                {"packaging_size": "3kg",  "price": 615000, "stock_quantity": 12},
            ],
        },
        {
            "name": "Kalkun Panggang Sehat",
            "description": "Kalkun tanpa lemak yang dipanggang perlahan dengan ubi jalar manis. Rendah kalori untuk menjaga berat badan ideal.",
            "variants": [
                {"packaging_size": "250g", "price": 62000, "stock_quantity": 65},
                {"packaging_size": "1kg",  "price": 215000, "stock_quantity": 32},
                {"packaging_size": "3kg",  "price": 565000, "stock_quantity": 14},
            ],
        },
        {
            "name": "Kambing Kukus Spesial",
            "description": "Daging kambing muda yang dikukus dengan wortel dan kentang. Sumber protein alternatif untuk anjing dewasa.",
            "variants": [
                {"packaging_size": "250g", "price": 70000, "stock_quantity": 55},
                {"packaging_size": "1kg",  "price": 245000, "stock_quantity": 28},
                {"packaging_size": "3kg",  "price": 640000, "stock_quantity": 10},
            ],
        },
        {
            "name": "Hati Ayam Kukus Bergizi",
            "description": "Hati ayam segar yang dikukus sempurna, kaya vitamin A dan mineral untuk sistem imun yang kuat.",
            "variants": [
                {"packaging_size": "200g", "price": 48000, "stock_quantity": 80},
                {"packaging_size": "500g", "price": 110000, "stock_quantity": 45},
                {"packaging_size": "1kg",  "price": 205000, "stock_quantity": 25},
            ],
        },
        {
            "name": "Kelinci Rebus Hipoalergenik",
            "description": "Daging kelinci yang direbus lembut, pilihan terbaik untuk anjing dengan alergi protein umum.",
            "variants": [
                {"packaging_size": "250g", "price": 75000, "stock_quantity": 50},
                {"packaging_size": "1kg",  "price": 265000, "stock_quantity": 25},
                {"packaging_size": "2kg",  "price": 485000, "stock_quantity": 12},
            ],
        },
        {
            "name": "Puyuh Kukus Premium",
            "description": "Burung puyuh kukus utuh dengan tulang lunak, protein novel untuk anjing dengan sensitivitas makanan.",
            "variants": [
                {"packaging_size": "300g", "price": 82000, "stock_quantity": 45},
                {"packaging_size": "1kg",  "price": 285000, "stock_quantity": 22},
                {"packaging_size": "2kg",  "price": 525000, "stock_quantity": 10},
            ],
        },
        {
            "name": "Domba Panggang Mediterania",
            "description": "Daging domba muda dipanggang dengan rosemary dan ubi jalar. Kaya asam amino esensial.",
            "variants": [
                {"packaging_size": "250g", "price": 78000, "stock_quantity": 55},
                {"packaging_size": "1kg",  "price": 275000, "stock_quantity": 30},
                {"packaging_size": "3kg",  "price": 720000, "stock_quantity": 12},
            ],
        },
        {
            "name": "Ikan Kod Kukus dengan Sayuran",
            "description": "Ikan kod putih dikukus dengan brokoli dan wortel. Rendah lemak, tinggi protein berkualitas.",
            "variants": [
                {"packaging_size": "250g", "price": 68000, "stock_quantity": 60},
                {"packaging_size": "1kg",  "price": 238000, "stock_quantity": 32},
                {"packaging_size": "2kg",  "price": 445000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Bison Panggang Wild",
            "description": "Daging bison grass-fed yang dipanggang, sumber protein tanpa lemak untuk anjing aktif.",
            "variants": [
                {"packaging_size": "250g", "price": 95000, "stock_quantity": 40},
                {"packaging_size": "1kg",  "price": 345000, "stock_quantity": 20},
                {"packaging_size": "2kg",  "price": 645000, "stock_quantity": 8},
            ],
        },
        {
            "name": "Green Tripe Rebus Sapi",
            "description": "Babat sapi hijau direbus lembut, kaya probiotik alami dan enzim pencernaan.",
            "variants": [
                {"packaging_size": "300g", "price": 55000, "stock_quantity": 70},
                {"packaging_size": "1kg",  "price": 175000, "stock_quantity": 38},
                {"packaging_size": "2kg",  "price": 325000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Jantung Sapi Kukus Nutrisi",
            "description": "Jantung sapi dikukus sempurna, tinggi taurin untuk kesehatan jantung anjing.",
            "variants": [
                {"packaging_size": "200g", "price": 52000, "stock_quantity": 65},
                {"packaging_size": "500g", "price": 125000, "stock_quantity": 35},
                {"packaging_size": "1kg",  "price": 235000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Venison Panggang dengan Quinoa",
            "description": "Daging rusa wild panggang dengan quinoa dan bayam. Protein novel premium untuk anjing pemilih.",
            "variants": [
                {"packaging_size": "250g", "price": 98000, "stock_quantity": 35},
                {"packaging_size": "1kg",  "price": 365000, "stock_quantity": 18},
                {"packaging_size": "2kg",  "price": 685000, "stock_quantity": 8},
            ],
        },
    ],
    "Raw": [
        {
            "name": "Daging Sapi Mentah Segar",
            "description": "100% daging sapi mentah segar tanpa pengawet, kaya akan enzim alami dan nutrisi lengkap untuk diet BARF anjing Anda.",
            "variants": [
                {"packaging_size": "500g", "price": 75000, "stock_quantity": 90},
                {"packaging_size": "1kg",  "price": 138000, "stock_quantity": 50},
                {"packaging_size": "3kg",  "price": 385000, "stock_quantity": 25},
            ],
        },
        {
            "name": "Ayam Mentah Organik",
            "description": "Ayam organik mentah dengan tulang lunak, sempurna untuk anjing segala usia. Mengandung kalsium dan fosfor alami.",
            "variants": [
                {"packaging_size": "500g", "price": 65000, "stock_quantity": 95},
                {"packaging_size": "1kg",  "price": 120000, "stock_quantity": 55},
                {"packaging_size": "3kg",  "price": 335000, "stock_quantity": 28},
            ],
        },
        {
            "name": "Salmon Mentah Premium",
            "description": "Salmon Norwegia mentah berkualitas tinggi, sumber terbaik omega-3 untuk kesehatan jantung dan otak anjing.",
            "variants": [
                {"packaging_size": "500g", "price": 95000, "stock_quantity": 70},
                {"packaging_size": "1kg",  "price": 175000, "stock_quantity": 40},
                {"packaging_size": "3kg",  "price": 485000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Bebek Mentah Utuh",
            "description": "Bebek mentah utuh dengan jeroan, ideal untuk anjing yang menjalani diet mentah lengkap dan seimbang.",
            "variants": [
                {"packaging_size": "500g", "price": 88000, "stock_quantity": 65},
                {"packaging_size": "1kg",  "price": 162000, "stock_quantity": 38},
                {"packaging_size": "3kg",  "price": 450000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Kelinci Mentah Premium",
            "description": "Daging kelinci mentah hipoalergenik, pilihan terbaik untuk anjing dengan alergi protein umum seperti ayam atau sapi.",
            "variants": [
                {"packaging_size": "500g", "price": 98000, "stock_quantity": 50},
                {"packaging_size": "1kg",  "price": 182000, "stock_quantity": 30},
                {"packaging_size": "3kg",  "price": 505000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Organ Mix Mentah",
            "description": "Campuran jeroan segar (hati, jantung, ginjal) kaya vitamin dan mineral untuk nutrisi optimal anjing.",
            "variants": [
                {"packaging_size": "250g", "price": 55000, "stock_quantity": 80},
                {"packaging_size": "1kg",  "price": 195000, "stock_quantity": 42},
                {"packaging_size": "2kg",  "price": 365000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Hati Sapi Mentah Segar",
            "description": "Hati sapi 100% mentah, super food kaya vitamin A, B12, zat besi dan folat untuk energi maksimal.",
            "variants": [
                {"packaging_size": "300g", "price": 52000, "stock_quantity": 85},
                {"packaging_size": "1kg",  "price": 168000, "stock_quantity": 45},
                {"packaging_size": "2kg",  "price": 315000, "stock_quantity": 22},
            ],
        },
        {
            "name": "Kalkun Mentah Ground",
            "description": "Daging kalkun giling mentah rendah lemak, cocok untuk diet BARF dan menjaga berat badan ideal.",
            "variants": [
                {"packaging_size": "500g", "price": 72000, "stock_quantity": 75},
                {"packaging_size": "1kg",  "price": 135000, "stock_quantity": 40},
                {"packaging_size": "3kg",  "price": 375000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Leher Ayam Mentah dengan Tulang",
            "description": "Leher ayam mentah utuh, sumber kalsium alami dan latihan dental untuk gigi sehat anjing.",
            "variants": [
                {"packaging_size": "500g", "price": 58000, "stock_quantity": 90},
                {"packaging_size": "1kg",  "price": 105000, "stock_quantity": 50},
                {"packaging_size": "2kg",  "price": 195000, "stock_quantity": 28},
            ],
        },
        {
            "name": "Ikan Sarden Mentah Utuh",
            "description": "Sarden mentah utuh dengan tulang lunak, kaya omega-3 dan kalsium untuk kesehatan sendi.",
            "variants": [
                {"packaging_size": "400g", "price": 62000, "stock_quantity": 65},
                {"packaging_size": "1kg",  "price": 145000, "stock_quantity": 35},
                {"packaging_size": "2kg",  "price": 275000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Lidah Sapi Mentah",
            "description": "Lidah sapi mentah utuh, tekstur lembut kaya protein dan vitamin B kompleks.",
            "variants": [
                {"packaging_size": "400g", "price": 85000, "stock_quantity": 50},
                {"packaging_size": "1kg",  "price": 198000, "stock_quantity": 25},
                {"packaging_size": "2kg",  "price": 375000, "stock_quantity": 12},
            ],
        },
        {
            "name": "Paha Domba Mentah dengan Tulang",
            "description": "Paha domba mentah dengan tulang, sumber protein dan kalsium untuk anjing ras besar.",
            "variants": [
                {"packaging_size": "600g", "price": 95000, "stock_quantity": 55},
                {"packaging_size": "1.5kg", "price": 225000, "stock_quantity": 28},
                {"packaging_size": "3kg",  "price": 425000, "stock_quantity": 14},
            ],
        },
        {
            "name": "Ginjal Sapi Mentah",
            "description": "Ginjal sapi mentah segar, tinggi vitamin B dan selenium untuk detoksifikasi alami.",
            "variants": [
                {"packaging_size": "300g", "price": 48000, "stock_quantity": 70},
                {"packaging_size": "1kg",  "price": 148000, "stock_quantity": 38},
                {"packaging_size": "2kg",  "price": 275000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Cumi Mentah Fresh",
            "description": "Cumi-cumi mentah segar dari laut, sumber taurin dan protein laut untuk variasi diet.",
            "variants": [
                {"packaging_size": "400g", "price": 68000, "stock_quantity": 60},
                {"packaging_size": "1kg",  "price": 158000, "stock_quantity": 32},
                {"packaging_size": "2kg",  "price": 295000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Telur Puyuh Mentah Organik",
            "description": "Telur puyuh organik mentah utuh dengan cangkang, sumber kalsium dan biotin untuk bulu sehat.",
            "variants": [
                {"packaging_size": "12 butir", "price": 35000, "stock_quantity": 100},
                {"packaging_size": "36 butir", "price": 95000, "stock_quantity": 55},
                {"packaging_size": "72 butir", "price": 175000, "stock_quantity": 28},
            ],
        },
    ],
    "Dehydrated": [
        {
            "name": "Jerky Ayam Kering Premium",
            "description": "Potongan daging ayam yang dikeringkan dengan udara, tanpa bahan pengawet. Camilan sehat tinggi protein untuk latihan anjing.",
            "variants": [
                {"packaging_size": "100g", "price": 48000, "stock_quantity": 120},
                {"packaging_size": "300g", "price": 125000, "stock_quantity": 65},
                {"packaging_size": "1kg",  "price": 385000, "stock_quantity": 30},
            ],
        },
        {
            "name": "Ikan Teri Kering Renyah",
            "description": "Ikan teri kecil yang dikeringkan sempurna, sumber kalsium alami dan omega-3 untuk kesehatan tulang dan sendi.",
            "variants": [
                {"packaging_size": "100g", "price": 42000, "stock_quantity": 110},
                {"packaging_size": "300g", "price": 115000, "stock_quantity": 60},
                {"packaging_size": "1kg",  "price": 350000, "stock_quantity": 28},
            ],
        },
        {
            "name": "Sapi Dendeng Kering",
            "description": "Dendeng sapi murni tanpa garam dan bumbu, dikeringkan beku untuk mempertahankan rasa dan nutrisi maksimal.",
            "variants": [
                {"packaging_size": "100g", "price": 58000, "stock_quantity": 95},
                {"packaging_size": "300g", "price": 155000, "stock_quantity": 50},
                {"packaging_size": "1kg",  "price": 475000, "stock_quantity": 22},
            ],
        },
        {
            "name": "Sayuran Kering Campur",
            "description": "Kombinasi wortel, labu, dan ubi manis yang dikeringkan. Topping sehat rendah kalori untuk makanan utama anjing.",
            "variants": [
                {"packaging_size": "150g", "price": 35000, "stock_quantity": 100},
                {"packaging_size": "500g", "price": 95000, "stock_quantity": 55},
                {"packaging_size": "1kg",  "price": 165000, "stock_quantity": 25},
            ],
        },
        {
            "name": "Hati Sapi Kering Gurih",
            "description": "Hati sapi yang dikeringkan perlahan, camilan super bergizi tinggi vitamin A untuk kesehatan mata dan sistem imun.",
            "variants": [
                {"packaging_size": "80g",  "price": 52000, "stock_quantity": 85},
                {"packaging_size": "250g", "price": 145000, "stock_quantity": 45},
                {"packaging_size": "800g", "price": 425000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Paru-Paru Sapi Kering",
            "description": "Paru-paru sapi ringan dan renyah, camilan rendah lemak sempurna untuk anjing yang sedang diet.",
            "variants": [
                {"packaging_size": "100g", "price": 38000, "stock_quantity": 105},
                {"packaging_size": "350g", "price": 105000, "stock_quantity": 58},
                {"packaging_size": "1kg",  "price": 285000, "stock_quantity": 26},
            ],
        },
        {
            "name": "Salmon Jerky Kering",
            "description": "Strip salmon dikeringkan udara, kaya omega-3 DHA dan EPA untuk kulit dan bulu berkilau.",
            "variants": [
                {"packaging_size": "80g",  "price": 68000, "stock_quantity": 75},
                {"packaging_size": "250g", "price": 195000, "stock_quantity": 40},
                {"packaging_size": "800g", "price": 585000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Telinga Babi Kering",
            "description": "Telinga babi utuh dikeringkan, camilan dental alami untuk membersihkan gigi dan gusi.",
            "variants": [
                {"packaging_size": "2 pieces", "price": 35000, "stock_quantity": 120},
                {"packaging_size": "6 pieces", "price": 95000, "stock_quantity": 65},
                {"packaging_size": "15 pieces", "price": 215000, "stock_quantity": 30},
            ],
        },
        {
            "name": "Jantung Ayam Kering Renyah",
            "description": "Jantung ayam dikeringkan beku, tinggi taurin untuk kesehatan jantung dan penglihatan.",
            "variants": [
                {"packaging_size": "100g", "price": 55000, "stock_quantity": 90},
                {"packaging_size": "300g", "price": 148000, "stock_quantity": 48},
                {"packaging_size": "1kg",  "price": 445000, "stock_quantity": 22},
            ],
        },
        {
            "name": "Lidah Domba Kering Premium",
            "description": "Lidah domba utuh dikeringkan, tekstur kenyal tinggi protein untuk anjing pemilih.",
            "variants": [
                {"packaging_size": "1 piece", "price": 45000, "stock_quantity": 70},
                {"packaging_size": "3 pieces", "price": 125000, "stock_quantity": 38},
                {"packaging_size": "10 pieces", "price": 395000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Wortel Kering Chips",
            "description": "Wortel iris tipis dikeringkan, camilan rendah kalori tinggi serat dan beta-karoten.",
            "variants": [
                {"packaging_size": "100g", "price": 28000, "stock_quantity": 110},
                {"packaging_size": "300g", "price": 75000, "stock_quantity": 60},
                {"packaging_size": "1kg",  "price": 225000, "stock_quantity": 28},
            ],
        },
        {
            "name": "Ceker Ayam Kering",
            "description": "Ceker ayam utuh dikeringkan, sumber glukosamin dan kolagen untuk sendi sehat.",
            "variants": [
                {"packaging_size": "5 pieces", "price": 42000, "stock_quantity": 95},
                {"packaging_size": "15 pieces", "price": 115000, "stock_quantity": 52},
                {"packaging_size": "30 pieces", "price": 215000, "stock_quantity": 25},
            ],
        },
        {
            "name": "Ubi Jalar Kering Strips",
            "description": "Ubi jalar dipotong strip dan dikeringkan, sumber karbohidrat kompleks dan vitamin A.",
            "variants": [
                {"packaging_size": "120g", "price": 38000, "stock_quantity": 100},
                {"packaging_size": "400g", "price": 105000, "stock_quantity": 55},
                {"packaging_size": "1kg",  "price": 245000, "stock_quantity": 26},
            ],
        },
        {
            "name": "Ampela Bebek Kering",
            "description": "Ampela bebek dikeringkan sempurna, tekstur kenyal tinggi protein rendah lemak.",
            "variants": [
                {"packaging_size": "100g", "price": 48000, "stock_quantity": 80},
                {"packaging_size": "300g", "price": 135000, "stock_quantity": 42},
                {"packaging_size": "1kg",  "price": 395000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Kale Kering Powder",
            "description": "Kale organik dikeringkan dan digiling, superfood topping tinggi antioksidan dan vitamin K.",
            "variants": [
                {"packaging_size": "50g",  "price": 45000, "stock_quantity": 85},
                {"packaging_size": "150g", "price": 125000, "stock_quantity": 45},
                {"packaging_size": "500g", "price": 385000, "stock_quantity": 20},
            ],
        },
    ],
    "Supplement": [
        {
            "name": "Multivitamin Lengkap Harian",
            "description": "Suplemen multivitamin dan mineral lengkap untuk mendukung kesehatan menyeluruh anjing setiap hari.",
            "variants": [
                {"packaging_size": "60 tablet",  "price": 125000, "stock_quantity": 90},
                {"packaging_size": "120 tablet", "price": 225000, "stock_quantity": 50},
                {"packaging_size": "240 tablet", "price": 395000, "stock_quantity": 25},
            ],
        },
        {
            "name": "Omega-3 Fish Oil Plus",
            "description": "Minyak ikan murni kaya EPA dan DHA untuk kesehatan kulit, bulu berkilau, dan fungsi otak optimal.",
            "variants": [
                {"packaging_size": "100ml", "price": 95000, "stock_quantity": 85},
                {"packaging_size": "250ml", "price": 215000, "stock_quantity": 45},
                {"packaging_size": "500ml", "price": 385000, "stock_quantity": 22},
            ],
        },
        {
            "name": "Probiotik Pencernaan Sehat",
            "description": "Suplemen probiotik 10 milyar CFU untuk menjaga kesehatan usus, meningkatkan pencernaan dan sistem imun.",
            "variants": [
                {"packaging_size": "30 kapsul",  "price": 115000, "stock_quantity": 75},
                {"packaging_size": "60 kapsul",  "price": 205000, "stock_quantity": 42},
                {"packaging_size": "120 kapsul", "price": 365000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Glukosamin & Kondroitin Sendi",
            "description": "Suplemen untuk kesehatan sendi dan tulang rawan, ideal untuk anjing senior atau ras besar yang aktif.",
            "variants": [
                {"packaging_size": "60 tablet",  "price": 145000, "stock_quantity": 70},
                {"packaging_size": "120 tablet", "price": 265000, "stock_quantity": 38},
                {"packaging_size": "180 tablet", "price": 375000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Kalsium & Vitamin D3",
            "description": "Suplemen kalsium dengan vitamin D3 untuk pertumbuhan tulang dan gigi yang kuat pada anak anjing.",
            "variants": [
                {"packaging_size": "100g", "price": 85000, "stock_quantity": 80},
                {"packaging_size": "300g", "price": 225000, "stock_quantity": 44},
                {"packaging_size": "600g", "price": 395000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Antioksidan Herbal Mix",
            "description": "Campuran antioksidan alami dari kunyit, spirulina, dan blueberry untuk melawan radikal bebas.",
            "variants": [
                {"packaging_size": "50g",  "price": 98000, "stock_quantity": 65},
                {"packaging_size": "150g", "price": 255000, "stock_quantity": 35},
                {"packaging_size": "300g", "price": 455000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Salmon Oil Pure Alaska",
            "description": "Minyak salmon murni dari Alaska, sumber premium omega-3 untuk anti-inflamasi dan kesehatan kardiovaskular.",
            "variants": [
                {"packaging_size": "120ml", "price": 105000, "stock_quantity": 80},
                {"packaging_size": "250ml", "price": 225000, "stock_quantity": 42},
                {"packaging_size": "500ml", "price": 415000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Nutritional Yeast Flakes Organik",
            "description": "Ragi nutrisi organik kaya vitamin B kompleks dan protein lengkap, topping lezat untuk makanan.",
            "variants": [
                {"packaging_size": "100g", "price": 65000, "stock_quantity": 75},
                {"packaging_size": "300g", "price": 175000, "stock_quantity": 40},
                {"packaging_size": "1kg",  "price": 525000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Kelp Seaweed Powder",
            "description": "Rumput laut kering bubuk, sumber iodine alami untuk kesehatan tiroid dan metabolisme.",
            "variants": [
                {"packaging_size": "50g",  "price": 55000, "stock_quantity": 85},
                {"packaging_size": "150g", "price": 148000, "stock_quantity": 45},
                {"packaging_size": "400g", "price": 365000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Kunyit Organik Plus Lada Hitam",
            "description": "Kunyit organik dengan piperin untuk absorpsi maksimal, anti-inflamasi alami untuk sendi.",
            "variants": [
                {"packaging_size": "60 kapsul",  "price": 95000, "stock_quantity": 70},
                {"packaging_size": "120 kapsul", "price": 175000, "stock_quantity": 38},
                {"packaging_size": "240 kapsul", "price": 315000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Bee Pollen Granules",
            "description": "Serbuk sari lebah granul, superfood kaya protein, vitamin, mineral dan enzim untuk energi.",
            "variants": [
                {"packaging_size": "100g", "price": 85000, "stock_quantity": 65},
                {"packaging_size": "300g", "price": 235000, "stock_quantity": 35},
                {"packaging_size": "600g", "price": 425000, "stock_quantity": 16},
            ],
        },
        {
            "name": "Spirulina Powder Premium",
            "description": "Spirulina organik bubuk, ganggang biru-hijau kaya protein, klorofil dan fitonutrien.",
            "variants": [
                {"packaging_size": "100g", "price": 78000, "stock_quantity": 75},
                {"packaging_size": "300g", "price": 215000, "stock_quantity": 40},
                {"packaging_size": "1kg",  "price": 645000, "stock_quantity": 18},
            ],
        },
        {
            "name": "Kolagen Peptida Bubuk",
            "description": "Kolagen hidrolisis dari sapi grass-fed, untuk kesehatan sendi, kulit dan pencernaan.",
            "variants": [
                {"packaging_size": "200g", "price": 125000, "stock_quantity": 60},
                {"packaging_size": "500g", "price": 285000, "stock_quantity": 32},
                {"packaging_size": "1kg",  "price": 525000, "stock_quantity": 15},
            ],
        },
        {
            "name": "Taurine Pure Powder",
            "description": "Taurin murni bubuk, asam amino esensial untuk kesehatan jantung, mata dan sistem saraf.",
            "variants": [
                {"packaging_size": "50g",  "price": 68000, "stock_quantity": 80},
                {"packaging_size": "150g", "price": 185000, "stock_quantity": 42},
                {"packaging_size": "400g", "price": 445000, "stock_quantity": 20},
            ],
        },
        {
            "name": "Vitamin E Natural Mixed Tocopherol",
            "description": "Vitamin E alami campuran tocoferol, antioksidan kuat untuk sistem imun dan kesehatan kulit.",
            "variants": [
                {"packaging_size": "60 softgel",  "price": 95000, "stock_quantity": 70},
                {"packaging_size": "120 softgel", "price": 175000, "stock_quantity": 38},
                {"packaging_size": "240 softgel", "price": 315000, "stock_quantity": 18},
            ],
        },
    ],
}

# Set Category.key to ingredient-style keys
KEY_OVERRIDES = {
    "Gently Cooked": "gently_cooked",
    "Raw": "raw",
    "Dehydrated": "dehydrated",
    "Supplement": "supplement",
}


class Command(BaseCommand):
    help = 'Seed products, variants, and images into the database'

    def parse_weight_from_packaging(self, size_str: str) -> Decimal:
        """
        Convert '250g', '1kg', '1.5kg', '2.5kg' into grams as Decimal.
        
        Examples:
            '250g'  -> 250
            '1kg'   -> 1000
            '1.5kg' -> 1500
        """
        if not size_str:
            return Decimal("0.00")

        s = str(size_str).strip().lower()

        try:
            if s.endswith("kg"):
                # e.g. "1kg", "1.5kg"
                num = float(s[:-2].strip() or 0)
                grams = int(round(num * 1000))
                return Decimal(str(grams))
            elif s.endswith("g"):
                # e.g. "250g", "900g"
                num = float(s[:-1].strip() or 0)
                grams = int(round(num))
                return Decimal(str(grams))
            else:
                # Unknown format
                self.stdout.write(self.style.WARNING(f"Format packaging_size tidak dikenal, weight=0: {size_str}"))
                return Decimal("0.00")
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"Gagal parse packaging_size '{size_str}': {e}"))
            return Decimal("0.00")

    def handle(self, *args, **options):
        # Clean existing products/variants/images
        self.stdout.write(self.style.WARNING("Menghapus SEMUA ProductImage, ProductVariant dan Product yang ada..."))
        ProductImage.objects.all().delete()
        ProductVariant.objects.all().delete()
        Product.objects.all().delete()
        self.stdout.write(self.style.SUCCESS("Berhasil menghapus produk, varian & gambar.\n"))

        created_products = 0
        created_variants = 0
        created_images = 0

        for category_name, products in PRODUCT_SEED.items():
            try:
                category = Category.objects.get(name=category_name)
            except Category.DoesNotExist:
                self.stdout.write(self.style.WARNING(f"Kategori tidak ditemukan, dilewati: {category_name}"))
                continue

            self.stdout.write(f"\n📂 Seeding kategori: {category_name}")

            for pdata in products:
                product = Product.objects.create(
                    name=pdata["name"],
                    description=pdata["description"],
                    category=category,
                    is_active=True,
                )
                created_products += 1

                # Create variants
                variant_objs = []
                for v in pdata["variants"]:
                    weight_grams = self.parse_weight_from_packaging(v["packaging_size"])

                    variant_objs.append(
                        ProductVariant(
                            product=product,
                            packaging_size=v["packaging_size"],
                            price=Decimal(str(v["price"])),
                            stock_quantity=v["stock_quantity"],
                            weight=weight_grams,
                        )
                    )

                ProductVariant.objects.bulk_create(variant_objs)
                created_variants += len(variant_objs)

                # Create 3-5 random images for each product
                num_images = random.randint(3, 5)
                selected_images = random.sample(AVAILABLE_IMAGES, num_images)
                
                image_objs = []
                for idx, img_url in enumerate(selected_images):
                    is_cover = (idx == 0)  # First image is cover
                    image_objs.append(
                        ProductImage(
                            product=product,
                            image_url=img_url,
                            alt_text=f"{product.name} - Gambar {idx + 1}",
                            is_cover=is_cover,
                        )
                    )
                
                ProductImage.objects.bulk_create(image_objs)
                created_images += len(image_objs)

                self.stdout.write(self.style.SUCCESS(
                    f"  ✅ {product.id} – {product.name} ({len(variant_objs)} varian, {len(image_objs)} gambar)"
                ))

        self.stdout.write(self.style.SUCCESS(
            f"\n✅ Selesai seeding. Produk: {created_products}, Varian: {created_variants}, Gambar: {created_images}"
        ))

        # Update Category.key values
        self.stdout.write("\n🔧 Memperbarui nilai Category.key...")
        for name, key in KEY_OVERRIDES.items():
            updated = Category.objects.filter(name=name).update(key=key)
            if updated:
                self.stdout.write(self.style.SUCCESS(f"  ✅ {name} -> key='{key}'"))
            else:
                self.stdout.write(self.style.WARNING(f"  ⚠️ Kategori '{name}' tidak ditemukan, dilewati"))

        self.stdout.write(self.style.SUCCESS("\n🎉 Seeding + update category key selesai."))
