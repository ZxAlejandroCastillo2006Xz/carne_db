from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver
from .logs import registrar_evento
from .seguridad import limpiar_fallos, registrar_fallo


@receiver(user_login_failed)
def al_fallar_login(sender, credentials, **kwargs):
    username = credentials.get("username", "")
    fallos = registrar_fallo(username)
    registrar_evento("LOGIN_FALLIDO", username, f"intento={fallos}")


@receiver(user_logged_in)
def al_iniciar_sesion(sender, request, user, **kwargs):
    limpiar_fallos(user.get_username())
    registrar_evento("LOGIN_EXITOSO", user.get_username())


@receiver(user_logged_out)
def al_cerrar_sesion(sender, request, user, **kwargs):
    if user:
        registrar_evento("LOGOUT", user.get_username())