import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('zombies', '0002_alter_mapa_min_ee'),
    ]

    operations = [
        migrations.AlterField(
            model_name='lobby',
            name='mapa',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='lobbies', to='zombies.mapa'),
        ),
        migrations.AddField(
            model_name='lobby',
            name='juego',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='lobbies', to='zombies.juego'),
        ),
        migrations.AddField(
            model_name='lobby',
            name='modo',
            field=models.CharField(choices=[('normal', 'Zombies Normal'), ('easter_egg', 'Zombies Easter Egg'), ('speedrun', 'Zombies Speedrun'), ('high_round', 'Zombies High Round')], default='normal', max_length=20),
        ),
        migrations.AddField(
            model_name='lobby',
            name='plataforma',
            field=models.CharField(choices=[('PC', 'PC'), ('PlayStation', 'PlayStation'), ('Xbox', 'Xbox')], default='PC', max_length=20),
        ),
        migrations.AddField(
            model_name='lobby',
            name='max_jugadores',
            field=models.PositiveSmallIntegerField(default=4, validators=[django.core.validators.MinValueValidator(2), django.core.validators.MaxValueValidator(4)]),
        ),
        migrations.AddField(
            model_name='lobby',
            name='privado',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='lobby',
            name='password',
            field=models.CharField(blank=True, max_length=128),
        ),
        migrations.AddField(
            model_name='lobby',
            name='codigo',
            field=models.CharField(blank=True, editable=False, max_length=20, null=True, unique=True),
        ),
        migrations.AddField(
            model_name='lobby',
            name='creado',
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.CreateModel(
            name='MiembroLobby',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('unido', models.DateTimeField(auto_now_add=True)),
                ('lobby', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='miembros', to='zombies.lobby')),
                ('usuario', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='membresias', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['unido'],
                'unique_together': {('lobby', 'usuario')},
            },
        ),
    ]
