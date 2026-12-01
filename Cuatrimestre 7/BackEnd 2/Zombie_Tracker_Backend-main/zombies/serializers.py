from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Juego, Lobby

Usuario = get_user_model()


class UsuarioSerializer(serializers.ModelSerializer):
    """Datos publicos del usuario (nunca incluye la contrasena)."""

    class Meta:
        model = Usuario
        fields = ['id', 'username', 'email', 'mic',
                  'gt_xbox', 'steam', 'psn', 'plutonium']
        read_only_fields = fields


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=6)

    def validate_username(self, value):
        value = value.strip()
        if Usuario.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('Este nombre de usuario ya existe.')
        return value

    def validate_email(self, value):
        value = value.strip()
        if Usuario.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('Este correo ya está registrado.')
        return value

    def validate(self, attrs):
        # Aplica los validadores de AUTH_PASSWORD_VALIDATORS de settings.py
        user = Usuario(username=attrs['username'], email=attrs['email'])
        try:
            validate_password(attrs['password'], user)
        except DjangoValidationError as e:
            raise serializers.ValidationError({'password': list(e.messages)})
        return attrs

    def create(self, validated_data):
        return Usuario.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
        )


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField()  # username o correo
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        identifier = attrs['identifier'].strip()
        password = attrs['password']

        username = identifier
        if '@' in identifier:
            match = Usuario.objects.filter(email__iexact=identifier).first()
            if match:
                username = match.username
        else:
            match = Usuario.objects.filter(username__iexact=identifier).first()
            if match:
                username = match.username

        user = authenticate(
            request=self.context.get('request'),
            username=username,
            password=password,
        )
        if user is None or not user.is_active:
            raise serializers.ValidationError('Usuario o contraseña incorrectos.')

        attrs['user'] = user
        return attrs


MODOS_POR_NOMBRE = {label: value for value, label in Lobby.MODOS}
PLATAFORMAS = [value for value, _ in Lobby.PLATAFORMAS]


class LobbySerializer(serializers.ModelSerializer):
    """Lobby tal como lo muestra el frontend (nunca incluye la contrasena)."""

    id = serializers.IntegerField(source='id_lobby', read_only=True)
    code = serializers.CharField(source='codigo', read_only=True)
    name = serializers.CharField(source='nombre_lobby', read_only=True)
    host = serializers.CharField(source='lider.username', read_only=True)
    game = serializers.SerializerMethodField()
    mode = serializers.CharField(source='get_modo_display', read_only=True)
    platform = serializers.CharField(source='plataforma', read_only=True)
    players = serializers.SerializerMethodField()
    maxPlayers = serializers.IntegerField(source='max_jugadores', read_only=True)
    private = serializers.BooleanField(source='privado', read_only=True)
    joined = serializers.SerializerMethodField()
    isHost = serializers.SerializerMethodField()
    members = serializers.SerializerMethodField()

    class Meta:
        model = Lobby
        fields = ['id', 'code', 'name', 'host', 'game', 'mode', 'platform',
                  'players', 'maxPlayers', 'private', 'joined', 'isHost',
                  'members']
        read_only_fields = fields

    def get_game(self, obj):
        if obj.juego_id:
            return obj.juego.nombre
        if obj.mapa_id:
            return obj.mapa.juego.nombre
        return ''

    def get_players(self, obj):
        return len(obj.miembros.all())

    def get_joined(self, obj):
        user = self.context['request'].user
        return any(m.usuario_id == user.id for m in obj.miembros.all())

    def get_isHost(self, obj):
        return obj.lider_id == self.context['request'].user.id

    def get_members(self, obj):
        """Integrantes de la sala con su estado de 'Listo' (en orden de llegada)."""
        return [
            {
                'username': m.usuario.username,
                'ready': m.listo,
                'isHost': m.usuario_id == obj.lider_id,
            }
            for m in obj.miembros.all()
        ]


class CreateLobbySerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    game = serializers.CharField()
    mode = serializers.ChoiceField(choices=list(MODOS_POR_NOMBRE.keys()))
    platform = serializers.ChoiceField(choices=PLATAFORMAS)
    maxPlayers = serializers.IntegerField(min_value=2, max_value=4, default=4)
    private = serializers.BooleanField(default=False)
    password = serializers.CharField(required=False, allow_blank=True, default='')

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Ponle un nombre a tu lobby.')
        return value

    def validate_game(self, value):
        juego = Juego.objects.filter(nombre__iexact=value.strip()).first()
        if juego is None:
            raise serializers.ValidationError('Ese juego no existe.')
        return juego

    def validate(self, attrs):
        attrs['password'] = attrs.get('password', '').strip()
        if attrs['private'] and len(attrs['password']) < 4:
            raise serializers.ValidationError(
                {'password': 'La contraseña debe tener al menos 4 caracteres.'}
            )
        return attrs
