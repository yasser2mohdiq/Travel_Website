from django.db import migrations

class Migration(migrations.Migration):

    dependencies = [
        ('voyages', '0004_alter_voyage_image'),
    ]

    operations = [
        migrations.RenameField(
            model_name='itineraire',
            old_name='lieu',
            new_name='nom',
        ),
    ] 