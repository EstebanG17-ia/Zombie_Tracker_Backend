from django.contrib import admin
from .models import Usuario, Juego, Mapa, Lobby, MiembroLobby, PasoEE


class MiembroLobbyInline(admin.TabularInline):
    model = MiembroLobby
    extra = 0


class LobbyAdmin(admin.ModelAdmin):
    list_display = ('nombre_lobby', 'codigo', 'lider', 'juego', 'modo',
                    'plataforma', 'privado', 'free_slots', 'creado')
    list_filter = ('juego', 'modo', 'plataforma', 'privado')
    readonly_fields = ('codigo', 'creado')
    # La contrasena se guarda con hash y solo se define desde la API
    exclude = ('password',)
    inlines = [MiembroLobbyInline]


admin.site.register(Usuario)
admin.site.register(Juego)
admin.site.register(Mapa)
admin.site.register(Lobby, LobbyAdmin)
admin.site.register(MiembroLobby)
admin.site.register(PasoEE)
