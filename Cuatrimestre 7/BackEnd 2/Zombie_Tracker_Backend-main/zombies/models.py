from django.db import models
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator


class Usuario(AbstractUser):
    mic = models.BooleanField(default=False)

    gt_xbox = models.CharField(max_length=100, blank=True, null=True)
    steam = models.CharField(max_length=100, blank=True, null=True)
    psn = models.CharField(max_length=100, blank=True, null=True)
    plutonium = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return self.username


class Juego(models.Model):
    id_juego = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)

    def __str__(self):
        return self.nombre


class Mapa(models.Model):
    id_mapa = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)

    juego = models.ForeignKey(
        Juego,
        on_delete=models.CASCADE,
        related_name='mapas'
    )

    easter_egg = models.BooleanField(default=False)

    min_ee = models.IntegerField(
        default=1,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(4)
        ]
    )

    dificultad = models.IntegerField(default=1)

    def __str__(self):
        return self.nombre


class Lobby(models.Model):
    MODOS = [
        ('normal', 'Zombies Normal'),
        ('easter_egg', 'Zombies Easter Egg'),
        ('speedrun', 'Zombies Speedrun'),
        ('high_round', 'Zombies High Round'),
    ]
    PLATAFORMAS = [
        ('PC', 'PC'),
        ('PlayStation', 'PlayStation'),
        ('Xbox', 'Xbox'),
    ]

    id_lobby = models.AutoField(primary_key=True)
    nombre_lobby = models.CharField(max_length=150)

    lider = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='lobbies'
    )

    # Juego del lobby (Black Ops 1, 2, 3, 4...)
    juego = models.ForeignKey(
        Juego,
        on_delete=models.CASCADE,
        related_name='lobbies',
        null=True,
        blank=True
    )

    # El mapa es opcional: el lobby se crea sin elegir mapa
    mapa = models.ForeignKey(
        Mapa,
        on_delete=models.SET_NULL,
        related_name='lobbies',
        null=True,
        blank=True
    )

    modo = models.CharField(max_length=20, choices=MODOS, default='normal')
    plataforma = models.CharField(max_length=20, choices=PLATAFORMAS, default='PC')

    max_jugadores = models.PositiveSmallIntegerField(
        default=4,
        validators=[
            MinValueValidator(2),
            MaxValueValidator(4)
        ]
    )

    privado = models.BooleanField(default=False)
    # Contrasena guardada con hash (nunca en texto plano)
    password = models.CharField(max_length=128, blank=True)

    # Codigo para unirse, por ejemplo DA-1001 (se genera al crear el lobby)
    codigo = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        editable=False
    )

    ee = models.BooleanField(default=False)
    free_slots = models.IntegerField(default=3)
    creado = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre_lobby

    def set_password(self, raw_password):
        self.password = make_password(raw_password) if raw_password else ''

    def check_password(self, raw_password):
        return check_password(raw_password, self.password)

    def sincronizar_slots(self):
        """Actualiza free_slots segun los jugadores que hay dentro."""
        libres = max(0, self.max_jugadores - self.miembros.count())
        Lobby.objects.filter(pk=self.pk).update(free_slots=libres)
        self.free_slots = libres

    def save(self, *args, **kwargs):
        self.ee = self.modo == 'easter_egg'
        creando = self._state.adding
        super().save(*args, **kwargs)

        if creando:
            if not self.codigo:
                self.codigo = f"DA-{1000 + self.pk}"
                Lobby.objects.filter(pk=self.pk).update(codigo=self.codigo)
            # El lider siempre queda dentro de su propio lobby
            MiembroLobby.objects.get_or_create(lobby=self, usuario=self.lider)
            self.sincronizar_slots()


class MiembroLobby(models.Model):
    lobby = models.ForeignKey(
        Lobby,
        on_delete=models.CASCADE,
        related_name='miembros'
    )

    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='membresias'
    )

    unido = models.DateTimeField(auto_now_add=True)

    # El jugador marco "Listo" en la sala de espera
    listo = models.BooleanField(default=False)

    class Meta:
        unique_together = ('lobby', 'usuario')
        ordering = ['unido']

    def __str__(self):
        return f"{self.usuario.username} en {self.lobby.nombre_lobby}"


class PasoEE(models.Model):
    id_paso = models.AutoField(primary_key=True)

    mapa = models.ForeignKey(
        Mapa,
        on_delete=models.CASCADE,
        related_name='pasos_ee'
    )

    orden = models.IntegerField()
    descripcion = models.TextField()

    class Meta:
        ordering = ['orden']

    def __str__(self):
        return f"{self.mapa.nombre} - Paso {self.orden}"
