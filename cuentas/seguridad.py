from django.core.cache import cache
from config import constantes_iso as ISO


def _clave(username):
    return f"login_fallos:{username.lower()}"


def esta_bloqueado(username):
    return cache.get(_clave(username), 0) >= ISO.MAX_INTENTOS_LOGIN_FALLIDOS


def registrar_fallo(username):
    clave = _clave(username)
    fallos = cache.get(clave, 0) + 1
    # Al llegar al umbral, el bloqueo dura TIEMPO_BLOQUEO_CUENTA_SEGUNDOS desde ese momento
    cache.set(clave, fallos, ISO.TIEMPO_BLOQUEO_CUENTA_SEGUNDOS)
    return fallos


def limpiar_fallos(username):
    cache.delete(_clave(username))