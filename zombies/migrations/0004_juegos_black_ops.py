from django.db import migrations

JUEGOS = ['Black Ops 1', 'Black Ops 2', 'Black Ops 3', 'Black Ops 4']


def cargar_juegos(apps, schema_editor):
    """Normaliza los nombres existentes (p. ej. 'Black ops 3') y agrega los que falten."""
    Juego = apps.get_model('zombies', 'Juego')

    existentes = {j.nombre.strip().lower(): j for j in Juego.objects.all()}

    for nombre in JUEGOS:
        juego = existentes.get(nombre.lower())
        if juego is None:
            Juego.objects.create(nombre=nombre)
        elif juego.nombre != nombre:
            juego.nombre = nombre
            juego.save(update_fields=['nombre'])


class Migration(migrations.Migration):

    dependencies = [
        ('zombies', '0003_lobby_conexion_frontend'),
    ]

    operations = [
        migrations.RunPython(cargar_juegos, migrations.RunPython.noop),
    ]
