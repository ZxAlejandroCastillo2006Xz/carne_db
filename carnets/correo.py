from django.core.mail import EmailMessage

from cuentas.logs import registrar_evento
from . import qr as qrlib
from .pdf import generar_pdf


def enviar_carnet_aprobado(solicitud, url_verificacion):
    """Envía el carnet en PDF al solicitante. Devuelve True/False sin lanzar excepciones."""
    s = solicitud
    pdf = generar_pdf(s, qrlib.qr_png(url_verificacion))
    cuerpo = (
        f"Hola {s.nombres},\n\n"
        "Tu solicitud de carnet fue aprobada. Adjuntamos tu carnet en PDF.\n\n"
        "Resumen del trámite:\n"
        f"  Folio: {s.uuid}\n"
        f"  Tipo de solicitud: {s.get_tipo_solicitud_display()}\n"
        f"  Estado: {s.get_estado_display()}\n"
        f"  Sede de retiro: {s.sede_retiro}\n\n"
        f"Puedes verificar su autenticidad escaneando el QR o en:\n{url_verificacion}\n\n"
        "Este es un mensaje automático."
    )
    msg = EmailMessage(subject="Tu carnet fue aprobado", body=cuerpo, to=[s.email])
    msg.attach(f"carnet-{str(s.uuid)[:8]}.pdf", pdf, "application/pdf")
    try:
        msg.send(fail_silently=False)
    except Exception as exc:  # A.8.12: solo el tipo de error, nunca el detalle de la conexión
        registrar_evento("CORREO_FALLIDO", "-", f"uuid={s.uuid} tipo={type(exc).__name__}")
        return False
    registrar_evento("CORREO_ENVIADO", "-", f"uuid={s.uuid}")
    return True
