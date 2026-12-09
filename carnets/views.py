import base64
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core import signing
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from config import constantes_iso as ISO
from cuentas.logs import registrar_evento
from . import qr as qrlib
from .correo import enviar_carnet_aprobado
from .forms import CambioEstadoForm, SolicitudCarnetForm
from .models import SolicitudCarnet
from .pdf import generar_pdf


def _es_gestor(user):
    return (
        user.is_superuser
        or user.has_perm("carnets.cambiar_estado_solicitud")
        or user.groups.filter(name__in=["Operador", "Administrador"]).exists()
    )


def _url_verificacion(request, solicitud):
    token = qrlib.generar_token(solicitud)
    ruta = reverse("carnets:verificar", kwargs={"token": token})
    return request.build_absolute_uri(ruta)


@login_required
def solicitudes_lista(request):
    if _es_gestor(request.user):
        solicitudes = SolicitudCarnet.objects.select_related("solicitante").order_by("-fecha_creacion")
    else:
        solicitudes = SolicitudCarnet.objects.filter(solicitante=request.user).order_by("-fecha_creacion")

    estado = request.GET.get("estado", "")
    if estado:
        solicitudes = solicitudes.filter(estado=estado)

    return render(request, "carnets/lista.html", {
        "solicitudes": solicitudes,
        "estado_actual": estado,
        "es_gestor": _es_gestor(request.user),
    })


@login_required
@permission_required("carnets.add_solicitudcarnet", raise_exception=True)
def solicitud_crear(request):
    form = SolicitudCarnetForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        solicitud = form.save(commit=False)
        solicitud.solicitante = request.user
        solicitud.save()
        registrar_evento("SOLICITUD_CREADA", request.user.username, f"uuid={solicitud.uuid}")
        messages.success(request, "Solicitud registrada correctamente.")
        return redirect("carnets:detalle", uuid=solicitud.uuid)
    return render(request, "carnets/solicitar.html", {"form": form})


@login_required
def solicitud_detalle(request, uuid):
    solicitud = get_object_or_404(SolicitudCarnet, uuid=uuid)
    if not _es_gestor(request.user) and solicitud.solicitante != request.user:
        messages.error(request, "No tienes permiso para acceder a esta solicitud.")
        return redirect("carnets:lista")

    qr_base64 = None
    url_verif = None
    if solicitud.estado == SolicitudCarnet.Estado.APROBADO:
        url_verif = _url_verificacion(request, solicitud)
        qr_base64 = base64.b64encode(qrlib.qr_png(url_verif)).decode("ascii")

    foto_base64 = None
    if solicitud.foto_bytes:
        foto_base64 = base64.b64encode(bytes(solicitud.foto_bytes)).decode("ascii")

    form_estado = (
        CambioEstadoForm(initial={"estado": solicitud.estado, "observaciones": solicitud.observaciones})
        if _es_gestor(request.user)
        else None
    )

    return render(request, "carnets/detalle.html", {
        "solicitud": solicitud,
        "qr_base64": qr_base64,
        "url_verif": url_verif,
        "foto_base64": foto_base64,
        "form_estado": form_estado,
        "es_gestor": _es_gestor(request.user),
    })


@login_required
@permission_required("carnets.cambiar_estado_solicitud", raise_exception=True)
@require_POST
def solicitud_cambiar_estado(request, uuid):
    solicitud = get_object_or_404(SolicitudCarnet, uuid=uuid)
    form = CambioEstadoForm(request.POST)
    if form.is_valid():
        nuevo_estado = form.cleaned_data["estado"]
        solicitud.estado = nuevo_estado
        solicitud.observaciones = form.cleaned_data.get("observaciones", "")
        solicitud.save()

        registrar_evento("ESTADO_ACTUALIZADO", request.user.username, f"uuid={solicitud.uuid} estado={nuevo_estado}")
        messages.success(request, "Estado actualizado.")

        if nuevo_estado == SolicitudCarnet.Estado.APROBADO:
            url_verif = _url_verificacion(request, solicitud)
            if enviar_carnet_aprobado(solicitud, url_verif):
                messages.success(request, "Se envió el carnet por correo al solicitante.")
            else:
                messages.warning(request, "No se pudo enviar el correo. Se registró el incidente.")

    return redirect("carnets:detalle", uuid=solicitud.uuid)


@login_required
def solicitud_pdf(request, uuid):
    solicitud = get_object_or_404(SolicitudCarnet, uuid=uuid)
    if not _es_gestor(request.user) and solicitud.solicitante != request.user:
        messages.error(request, "No tienes permiso para descargar este carnet.")
        return redirect("carnets:lista")
    if solicitud.estado != SolicitudCarnet.Estado.APROBADO:
        messages.error(request, "Solo se puede descargar el PDF de solicitudes aprobadas.")
        return redirect("carnets:detalle", uuid=solicitud.uuid)

    url_verif = _url_verificacion(request, solicitud)
    pdf_bytes = generar_pdf(solicitud, qrlib.qr_png(url_verif))
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="carnet-{str(solicitud.uuid)[:8]}.pdf"'
    return response


def verificar_qr(request, token):
    max_len = getattr(ISO, "MAX_LONGITUD_TOKEN", 300)
    if len(token) > max_len:
        return render(request, "carnets/verificar.html", {"valido": False, "error": "Token inválido."})

    try:
        datos = qrlib.leer_token(token)
        solicitud = SolicitudCarnet.objects.filter(
            uuid=datos.get("u"), estado=SolicitudCarnet.Estado.APROBADO
        ).first()
        if not solicitud:
            return render(request, "carnets/verificar.html", {"valido": False, "error": "Carnet no vigente."})
        return render(request, "carnets/verificar.html", {"valido": True, "solicitud": solicitud})
    except signing.SignatureExpired:
        return render(request, "carnets/verificar.html", {"valido": False, "error": "El código QR ha expirado."})
    except signing.BadSignature:
        return render(request, "carnets/verificar.html", {"valido": False, "error": "Firma criptográfica inválida."})


@login_required
@permission_required("carnets.delete_solicitudcarnet", raise_exception=True)
@require_POST
def solicitud_eliminar(request, uuid):
    solicitud = get_object_or_404(SolicitudCarnet, uuid=uuid)
    registrar_evento("SOLICITUD_ELIMINADA", request.user.username, f"uuid={solicitud.uuid}")
    solicitud.delete()
    messages.success(request, "Solicitud eliminada.")
    return redirect("carnets:lista")


@login_required
@permission_required("carnets.add_solicitudcarnet", raise_exception=True)
def solicitud_crear(request):
    form = SolicitudCarnetForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        s = form.save(commit=False)
        s.solicitante = request.user
        s.save()
        registrar_evento("SOLICITUD_CREADA", request.user.username, f"uuid={s.uuid}")
        messages.success(request, "Solicitud creada correctamente.")
        return redirect("carnets:detalle", uuid=s.uuid)
    return render(request, "carnets/formulario.html", {"form": form, "titulo": "Nueva solicitud"})


@login_required
@permission_required("carnets.change_solicitudcarnet", raise_exception=True)
def solicitud_editar(request, uuid):
    s = get_object_or_404(SolicitudCarnet, uuid=uuid)
    form = SolicitudCarnetForm(request.POST or None, request.FILES or None, instance=s)
    if "foto" in form.fields:
        form.fields["foto"].required = False
    if request.method == "POST" and form.is_valid():
        form.save()
        registrar_evento("SOLICITUD_EDITADA", request.user.username, f"uuid={s.uuid}")
        messages.success(request, "Solicitud actualizada.")
        return redirect("carnets:detalle", uuid=s.uuid)
    return render(request, "carnets/formulario.html", {"form": form, "s": s, "titulo": "Editar solicitud"})
