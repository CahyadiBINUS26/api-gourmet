from django.db import migrations

def create_initial_categories(apps, schema_editor):
    Category = apps.get_model("products", "Category")
    categories = [
        {"name": "Gently Cooked", "description": "Lightly cooked meals to preserve nutrients."},
        {"name": "Raw", "description": "Raw food diet for pets."},
        {"name": "Dehydrated", "description": "Air-dried or freeze-dried food products."},
        {"name": "Supplement", "description": "Vitamins, minerals, and other dietary supplements."},
    ]

    for cat in categories:
        Category.objects.get_or_create(
            name=cat["name"],
            defaults={"description": cat["description"]},
        )

def delete_initial_categories(apps, schema_editor):
    Category = apps.get_model("products", "Category")
    names = ["Gently Cooked", "Raw", "Dehydrated", "Supplement"]
    Category.objects.filter(name__in=names).delete()

class Migration(migrations.Migration):

    dependencies = [
        ("products", "0010_remove_productvariant_is_active"),
    ]

    operations = [
        migrations.RunPython(create_initial_categories, reverse_code=delete_initial_categories),
    ]