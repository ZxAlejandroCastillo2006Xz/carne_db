from io import BytesIO

import qrcode
from django.core import signing

from config import constantes_iso as ISO

SALT = "carnets.verificacion.v1"


def generar_token(solicitud):
    return signing.dumps({"u": str(solicitud.uuid)}, salt=SALT)


def leer_token(token):
    """Lanza signing.BadSignature (o SignatureExpired) si el token no es válido."""
    return signing.loads(token, salt=SALT, max_age=ISO.VIGENCIA_QR_SEGUNDOS)


def qr_png(url):
    img = qrcode.make(url, box_size=8, border=2)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()