from django.urls import path

from .views import (
    LobbyJoinByCodeView,
    LobbyJoinView,
    LobbyLeaveView,
    LobbyListCreateView,
    LobbyReadyView,
    LoginView,
    LogoutView,
    MeView,
    OptionsView,
    RegisterView,
)

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),
    path('auth/me/', MeView.as_view(), name='me'),

    path('options/', OptionsView.as_view(), name='options'),
    path('lobbies/', LobbyListCreateView.as_view(), name='lobbies'),
    path('lobbies/join-code/', LobbyJoinByCodeView.as_view(), name='lobby-join-code'),
    path('lobbies/<int:pk>/join/', LobbyJoinView.as_view(), name='lobby-join'),
    path('lobbies/<int:pk>/ready/', LobbyReadyView.as_view(), name='lobby-ready'),
    path('lobbies/<int:pk>/leave/', LobbyLeaveView.as_view(), name='lobby-leave'),
]
