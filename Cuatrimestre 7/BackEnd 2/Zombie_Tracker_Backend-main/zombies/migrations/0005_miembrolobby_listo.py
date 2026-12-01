from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('zombies', '0004_juegos_black_ops'),
    ]

    operations = [
        migrations.AddField(
            model_name='miembrolobby',
            name='listo',
            field=models.BooleanField(default=False),
        ),
    ]
