from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Lobby

Usuario = get_user_model()


class LobbyApiTests(APITestCase):
    def setUp(self):
        self.ana = Usuario.objects.create_user('ana', 'ana@test.com', 'clave123')
        self.beto = Usuario.objects.create_user('beto', 'beto@test.com', 'clave123')
        self.cris = Usuario.objects.create_user('cris', 'cris@test.com', 'clave123')

    def crear(self, user, **extra):
        self.client.force_authenticate(user)
        data = {
            'name': 'Mi lobby',
            'game': 'Black Ops 3',
            'mode': 'Zombies Easter Egg',
            'platform': 'PC',
            'maxPlayers': 2,
            'private': False,
            'password': '',
        }
        data.update(extra)
        return self.client.post('/api/lobbies/', data, format='json')

    def test_requiere_autenticacion(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/lobbies/').status_code, 401)

    def test_opciones(self):
        self.client.force_authenticate(self.ana)
        res = self.client.get('/api/options/')
        self.assertEqual(res.status_code, 200)
        self.assertIn('Black Ops 3', res.data['games'])
        self.assertIn('Zombies Speedrun', res.data['modes'])

    def test_crear_lobby(self):
        res = self.crear(self.ana)
        self.assertEqual(res.status_code, 201)
        self.assertTrue(res.data['code'].startswith('DA-'))
        self.assertEqual(res.data['players'], 1)
        self.assertTrue(res.data['isHost'])
        self.assertTrue(res.data['joined'])
        self.assertEqual(res.data['mode'], 'Zombies Easter Egg')

        lobby = Lobby.objects.get()
        self.assertTrue(lobby.ee)
        self.assertEqual(lobby.free_slots, 1)

    def test_unirse_y_lleno(self):
        lobby_id = self.crear(self.ana).data['id']

        self.client.force_authenticate(self.beto)
        res = self.client.post(f'/api/lobbies/{lobby_id}/join/')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['players'], 2)

        self.client.force_authenticate(self.cris)
        res = self.client.post(f'/api/lobbies/{lobby_id}/join/')
        self.assertEqual(res.status_code, 400)
        self.assertIn('lleno', res.data['message'])

    def test_lobby_privado(self):
        lobby = self.crear(self.ana, private=True, password='abcd').data
        self.assertTrue(lobby['private'])
        self.assertNotIn('password', lobby)

        self.client.force_authenticate(self.beto)
        res = self.client.post(f"/api/lobbies/{lobby['id']}/join/", {'password': 'mal'}, format='json')
        self.assertEqual(res.status_code, 400)

        res = self.client.post(f"/api/lobbies/{lobby['id']}/join/", {'password': 'abcd'}, format='json')
        self.assertEqual(res.status_code, 200)

    def test_contrasena_corta(self):
        res = self.crear(self.ana, private=True, password='ab')
        self.assertEqual(res.status_code, 400)

    def test_unirse_por_codigo(self):
        codigo = self.crear(self.ana).data['code']

        self.client.force_authenticate(self.beto)
        res = self.client.post('/api/lobbies/join-code/', {'code': codigo.lower()}, format='json')
        self.assertEqual(res.status_code, 200)

        res = self.client.post('/api/lobbies/join-code/', {'code': 'NOEXISTE'}, format='json')
        self.assertEqual(res.status_code, 404)

    def test_salir_y_cerrar(self):
        lobby_id = self.crear(self.ana, maxPlayers=4).data['id']

        self.client.force_authenticate(self.beto)
        self.client.post(f'/api/lobbies/{lobby_id}/join/')
        res = self.client.post(f'/api/lobbies/{lobby_id}/leave/')
        self.assertEqual(res.status_code, 204)
        self.assertEqual(Lobby.objects.get().miembros.count(), 1)

        # Si el lider se va, el lobby se cierra
        self.client.force_authenticate(self.ana)
        res = self.client.post(f'/api/lobbies/{lobby_id}/leave/')
        self.assertEqual(res.status_code, 204)
        self.assertEqual(Lobby.objects.count(), 0)

    def test_un_solo_lobby_a_la_vez(self):
        primero = self.crear(self.ana, name='Uno', maxPlayers=4).data['id']
        segundo = self.crear(self.beto, name='Dos', maxPlayers=4).data['id']

        self.client.force_authenticate(self.cris)
        self.client.post(f'/api/lobbies/{primero}/join/')
        self.client.post(f'/api/lobbies/{segundo}/join/')

        self.assertEqual(Lobby.objects.get(pk=primero).miembros.count(), 1)
        self.assertEqual(Lobby.objects.get(pk=segundo).miembros.count(), 2)
