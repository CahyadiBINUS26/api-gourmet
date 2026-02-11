from django.contrib.postgres.operations import TrigramExtension
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0014_alter_favorite_unique_together_and_more'), 
    ]

    operations = [
        TrigramExtension(),
    ]