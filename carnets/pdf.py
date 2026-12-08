from io import BytesIO

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ANCHO, ALTO = 85.6 * mm, 54 * mm


def _recortar(texto, maximo=30):
    return texto if len(texto) <= maximo else texto[: maximo - 1] + "…"


def generar_pdf(s, qr_bytes):
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=(ANCHO, ALTO))
    c.setTitle(f"Carnet {s.uuid}")

    # Banda superior
    c.setFillColor(colors.HexColor("#1e3a8a"))
    c.rect(0, ALTO - 9 * mm, ANCHO, 9 * mm, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(4 * mm, ALTO - 6 * mm, "CARNET DE IDENTIDAD")
    c.setFont("Helvetica", 4.8)
    c.drawRightString(ANCHO - 4 * mm, ALTO - 6 * mm, "ORGANIZACIÓN DE SERVICIOS PÚBLICOS · DEMO")

    # Foto incrustada desde la BD
    if s.foto_bytes:
        c.drawImage(
            ImageReader(BytesIO(bytes(s.foto_bytes))),
            4 * mm, 8 * mm, width=24 * mm, height=30 * mm,
            preserveAspectRatio=True, anchor="c", mask="auto",
        )
    c.setStrokeColor(colors.HexColor("#cbd5e1"))
    c.rect(4 * mm, 8 * mm, 24 * mm, 30 * mm, stroke=1, fill=0)

    # Datos
    c.setFillColor(colors.black)
    x = 31 * mm
    c.setFont("Helvetica-Bold", 9)
    c.drawString(x, 38 * mm, _recortar(s.apellidos.upper(), 24))
    c.setFont("Helvetica", 8.5)
    c.drawString(x, 33.5 * mm, _recortar(s.nombres, 26))

    c.setFont("Helvetica", 6.5)
    c.setFillColor(colors.HexColor("#64748b"))
    c.drawString(x, 28 * mm, "RUT")
    c.drawString(x, 21.5 * mm, "NACIMIENTO")
    c.drawString(x, 15 * mm, "EMITIDO")
    c.drawString(x + 18 * mm, 15 * mm, "ESTADO")

    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(x, 25 * mm, s.rut)
    c.drawString(x, 18.5 * mm, s.fecha_nacimiento.strftime("%d/%m/%Y"))
    emitido = timezone.localtime(s.fecha_modificacion).strftime("%d/%m/%Y")
    c.drawString(x, 12 * mm, emitido)
    c.setFont("Helvetica-Bold", 7)
    c.drawString(x + 18 * mm, 12 * mm, s.get_estado_display().upper())

    # QR de verificación
    c.drawImage(
        ImageReader(BytesIO(qr_bytes)),
        ANCHO - 21 * mm, 5 * mm, width=17 * mm, height=17 * mm,
    )
    c.setFont("Helvetica", 5)
    c.setFillColor(colors.HexColor("#64748b"))
    c.drawCentredString(ANCHO - 12.5 * mm, 3.2 * mm, "Verificar")
    c.setFont("Helvetica", 4.5)
    c.drawString(4 * mm, 3.2 * mm, f"Folio {s.uuid}")

    c.showPage()
    c.save()
    return buf.getvalue()