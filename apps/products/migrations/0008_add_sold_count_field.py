from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('products', '0007_add_review_rating_field'),
    ]

    operations = [
        migrations.AddField(
            model_name='product',
            name='sold_count',
            field=models.IntegerField(default=0),
        ),
    ]
