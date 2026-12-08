import logging
from config import constantes_iso as ISO

logger = logging.getLogger("seguridad")


def sanitizar(texto):
    """Elimina saltos de línea (log injection) y trunca a MAX_LONGITUD_MENSAJE_LOG bytes."""
    limpio = str(texto).replace("\n", " ").replace("\r", " ")
    datos = limpio.encode("utf-8")[: ISO.MAX_LONGITUD_MENSAJE_LOG]
    return datos.decode("utf-8", errors="ignore")


def registrar_evento(evento, usuario="-", detalle=""):
    logger.info(sanitizar(f"{evento} | usuario={usuario} | {detalle}"))