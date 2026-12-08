from config import constantes_iso as ISO


def enmascarar_rut(rut):
    """Deja visibles solo los últimos CARACTERES_VISIBLES_RUT_FINAL caracteres."""
    n = ISO.CARACTERES_VISIBLES_RUT_FINAL
    if len(rut) <= n:
        return "*" * len(rut)
    return "*" * (len(rut) - n) + rut[-n:]


def enmascarar_email(email):
    usuario, _, dominio = email.partition("@")
    if not dominio:
        return "***"
    return usuario[:1] + "***@" + dominio


def mensaje_seguro(texto):
    """A.8.12: nunca mostramos al usuario mensajes de error más largos que el umbral."""
    t = str(texto)
    limite = ISO.MAX_LONGITUD_ERROR_USUARIO
    return t if len(t) <= limite else t[: limite - 1] + "…"