from django.db import transaction
from django.db.models import Q
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Juego, Lobby, MiembroLobby
from .serializers import (
    CreateLobbySerializer,
    LobbySerializer,
    LoginSerializer,
    MODOS_POR_NOMBRE,
    RegisterSerializer,
    UsuarioSerializer,
)


def _first_error(errors):
    """Convierte los errores de DRF en un solo mensaje legible para el front."""
    for value in errors.values():
        if isinstance(value, (list, tuple)) and value:
            return str(value[0])
        return str(value)
    return 'Datos inválidos.'


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'message': _first_error(serializer.errors), 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = serializer.save()
        return Response(
            {'message': 'Cuenta creada correctamente.', 'user': UsuarioSerializer(user).data},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        if not serializer.is_valid():
            return Response(
                {'message': _first_error(serializer.errors)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = serializer.validated_data['user']
        token, _ = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'user': UsuarioSerializer(user).data})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """Devuelve el usuario del token actual (para mantener la sesion al recargar)."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UsuarioSerializer(request.user).data)


# ---------------------------------------------------------------------------
# Lobbies
# ---------------------------------------------------------------------------

def _lobbies_queryset():
    return (
        Lobby.objects
        .select_related('lider', 'juego', 'mapa__juego')
        .prefetch_related('miembros__usuario')
        .order_by('-creado', '-id_lobby')
    )


def _serialize(lobby, request):
    # Se vuelve a leer con prefetch para que players/joined salgan actualizados
    lobby = _lobbies_queryset().get(pk=lobby.pk)
    return LobbySerializer(lobby, context={'request': request}).data


def _error(message, code=status.HTTP_400_BAD_REQUEST):
    return Response({'message': message}, status=code)


def _salir_de_lobbies(user):
    """Saca al usuario de los lobbies donde esta. Si era el lider, el lobby se cierra."""
    for membresia in MiembroLobby.objects.filter(usuario=user).select_related('lobby'):
        lobby = membresia.lobby
        if lobby.lider_id == user.id:
            lobby.delete()
        else:
            membresia.delete()
            lobby.sincronizar_slots()


def _unirse(request, lobby, password):
    """Reglas para entrar a un lobby. Devuelve un Response."""
    user = request.user

    with transaction.atomic():
        if lobby.miembros.filter(usuario=user).exists():
            return _error('Ya estás en ese lobby.')

        if lobby.miembros.count() >= lobby.max_jugadores:
            return _error('Ese lobby está lleno.')

        if lobby.privado and not lobby.check_password(password or ''):
            return _error('Contraseña incorrecta.')

        _salir_de_lobbies(user)

        MiembroLobby.objects.create(lobby=lobby, usuario=user)
        lobby.sincronizar_slots()
        # Llego alguien nuevo: todos tienen que volver a marcar "Listo"
        lobby.miembros.update(listo=False)

    return Response(_serialize(lobby, request))


class OptionsView(APIView):
    """Opciones para los filtros y el formulario de crear lobby."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            'games': list(Juego.objects.order_by('nombre').values_list('nombre', flat=True)),
            'modes': list(MODOS_POR_NOMBRE.keys()),
            'platforms': [value for value, _ in Lobby.PLATAFORMAS],
        })


class LobbyListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = LobbySerializer(
            _lobbies_queryset(), many=True, context={'request': request}
        ).data
        return Response(data)

    def post(self, request):
        serializer = CreateLobbySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'message': _first_error(serializer.errors), 'errors': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )
        d = serializer.validated_data

        with transaction.atomic():
            # Solo se puede estar en un lobby a la vez
            _salir_de_lobbies(request.user)

            lobby = Lobby(
                nombre_lobby=d['name'],
                lider=request.user,
                juego=d['game'],
                modo=MODOS_POR_NOMBRE[d['mode']],
                plataforma=d['platform'],
                max_jugadores=d['maxPlayers'],
                privado=d['private'],
            )
            if d['private']:
                lobby.set_password(d['password'])
            lobby.save()  # tambien agrega al lider como miembro y genera el codigo

        return Response(_serialize(lobby, request), status=status.HTTP_201_CREATED)


class LobbyJoinView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        lobby = Lobby.objects.filter(pk=pk).first()
        if lobby is None:
            return _error('Ese lobby ya no existe.', status.HTTP_404_NOT_FOUND)
        return _unirse(request, lobby, request.data.get('password', ''))


class LobbyJoinByCodeView(APIView):
    """Unirse escribiendo el codigo (DA-1001) o el nombre exacto del lobby."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        query = str(request.data.get('code', '')).strip()
        if not query:
            return _error('Escribe el código o el nombre del lobby.')

        lobby = Lobby.objects.filter(
            Q(codigo__iexact=query) | Q(nombre_lobby__iexact=query)
        ).first()
        if lobby is None:
            return _error('No se encontró ningún lobby con ese código.', status.HTTP_404_NOT_FOUND)

        return _unirse(request, lobby, request.data.get('password', ''))


class LobbyReadyView(APIView):
    """Marca o desmarca al jugador actual como 'Listo' dentro de su lobby."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        lobby = Lobby.objects.filter(pk=pk).first()
        if lobby is None:
            return _error('Ese lobby ya no existe.', status.HTTP_404_NOT_FOUND)

        ready = request.data.get('ready')
        if not isinstance(ready, bool):
            return _error('Indica si estás listo o no.')

        actualizados = lobby.miembros.filter(usuario=request.user).update(listo=ready)
        if not actualizados:
            return _error('No estás en ese lobby.')

        return Response(_serialize(lobby, request))


class LobbyLeaveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        lobby = Lobby.objects.filter(pk=pk).first()
        if lobby is None:
            return _error('Ese lobby ya no existe.', status.HTTP_404_NOT_FOUND)

        with transaction.atomic():
            membresia = lobby.miembros.filter(usuario=request.user).first()
            if membresia is None:
                return _error('No estás en ese lobby.')

            if lobby.lider_id == request.user.id:
                lobby.delete()  # si el lider se va, el lobby se cierra
            else:
                membresia.delete()
                lobby.sincronizar_slots()

        return Response(status=status.HTTP_204_NO_CONTENT)
