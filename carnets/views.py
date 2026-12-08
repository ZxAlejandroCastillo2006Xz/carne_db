from collections import deque

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.core import signing
from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from cuentas.logs import registrar_evento
from .forms import SolicitudForm
from .models import SolicitudCarnet

from config import constantes_iso as ISO
from . import qr as qrlib
from .correo import enviar_carnet_aprobado
from .pdf import generar_pdf
from .utils import mensaje_seguro

def solicitudes_visibles(user):
    """A.8.2: el personal con permiso de gestión ve todo; el solicitante, solo lo suyo."""
    qs = SolicitudCarnet.objects.select_related("solicitante")
    if user.has_perm("carnets.cambiar_estado_solicitud"):
        return qs
    return qs.filter(solicitante=user)


class VisiblesMixin:
    slug_field = "uuid"
    slug_url_kwarg = "uuid"

    def get_queryset(self):
        return solicitudes_visibles(self.request.user)


class SolicitudLista(PermissionRequiredMixin, VisiblesMixin, ListView):
    permission_required = "carnets.view_solicitudcarnet"
    template_name = "carnets/lista.html"
    context_object_name = "solicitudes"
    paginate_by = 10

    def get_queryset(self):
        qs = super().get_queryset().defer("foto_bytes").order_by("-fecha_creacion")
        estado = self.request.GET.get("estado")
        if estado in SolicitudCarnet.Estado.values:
            qs = qs.filter(estado=estado)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        conteo = dict(
            solicitudes_visibles(self.request.user)
            .order_by()
            .values_list("estado")
            .annotate(n=Count("id"))
        )
        ctx["conteos"] = [
            (valor, etiqueta, conteo.get(valor, 0))
            for valor, etiqueta in SolicitudCarnet.Estado.choices
        ]
        ctx["total"] = sum(conteo.values())
        ctx["estado_actual"] = self.request.GET.get("estado", "")
        return ctx


class SolicitudDetalle(PermissionRequiredMixin, VisiblesMixin, DetailView):
    permission_required = "carnets.view_solicitudcarnet"
    template_name = "carnets/detalle.html"
    context_object_name = "s"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["estados"] = SolicitudCarnet.Estado.choices
        return ctx


class SolicitudCrear(PermissionRequiredMixin, CreateView):
    permission_required = "carnets.add_solicitudcarnet"
    form_class = SolicitudForm
    template_name = "carnets/formulario.html"
    extra_context = {"titulo": "Nueva solicitud de carnet"}

    def form_valid(self, form):
        form.instance.solicitante = self.request.user
        response = super().form_valid(form)
        registrar_evento("SOLICITUD_CREADA", self.request.user.username, f"uuid={self.object.uuid}")
        messages.success(self.request, "Solicitud registrada correctamente.")
        return response

    def get_success_url(self):
        return reverse("carnets:detalle", args=[self.object.uuid])


class SolicitudEditar(PermissionRequiredMixin, VisiblesMixin, UpdateView):
    permission_required = "carnets.change_solicitudcarnet"
    form_class = SolicitudForm
    template_name = "carnets/formulario.html"
    extra_context = {"titulo": "Editar solicitud"}

    def form_valid(self, form):
        response = super().form_valid(form)
        registrar_evento("SOLICITUD_EDITADA", self.request.user.username, f"uuid={self.object.uuid}")
        messages.success(self.request, "Solicitud actualizada.")
        return response

    def get_success_url(self):
        return reverse("carnets:detalle", args=[self.object.uuid])


class SolicitudEliminar(PermissionRequiredMixin, VisiblesMixin, DeleteView):
    permission_required = "carnets.delete_solicitudcarnet"
    template_name = "carnets/confirmar_eliminar.html"
    success_url = reverse_lazy("carnets:lista")
    context_object_name = "s"

    def form_valid(self, form):
        registrar_evento("SOLICITUD_ELIMINADA", self.request.user.username, f"uuid={self.object.uuid}")
        messages.success(self.request, "Solicitud eliminada.")
        return super().form_valid(form)


@login_required
@permission_required("carnets.cambiar_estado_solicitud", raise_exception=True)
@require_POST
def cambiar_estado(request, uuid):
    s = get_object_or_404(solicitudes_visibles(request.user), uuid=uuid)
    nuevo = request.POST.get("estado")
    if nuevo not in SolicitudCarnet.Estado.values:
        messages.error(request, mensaje_seguro("Estado no válido."))
        return redirect("carnets:detalle", uuid=s.uuid)

    anterior = s.estado
    s.estado = nuevo
    s.save()
    registrar_evento("SOLICITUD_ESTADO", request.user.username, f"uuid={s.uuid} {anterior}->{nuevo}")
    messages.success(request, "Estado actualizado.")

    # Correo solo al pasar a Aprobado (no en cada guardado)
    if nuevo == SolicitudCarnet.Estado.APROBADO and anterior != nuevo:
        if enviar_carnet_aprobado(s, _url_verificacion(request, s)):
            messages.success(request, "Se envió el carnet por correo al solicitante.")
        else:
            messages.warning(request, mensaje_seguro("No se pudo enviar el correo. Se registró el incidente."))
    return redirect("carnets:detalle", uuid=s.uuid)


@login_required
def foto(request, uuid):
    """Sirve la foto directamente desde la BD, solo a quien puede ver la solicitud."""
    s = get_object_or_404(solicitudes_visibles(request.user), uuid=uuid)
    if not s.foto_bytes:
        return HttpResponse(status=404)
    resp = HttpResponse(bytes(s.foto_bytes), content_type=s.foto_mime or "image/jpeg")
    resp["X-Content-Type-Options"] = "nosniff"
    return resp


def _url_verificacion(request, s):
    token = qrlib.generar_token(s)
    return request.build_absolute_uri(reverse("carnets:verificar", args=[token]))


@login_required
def qr_imagen(request, uuid):
    s = get_object_or_404(
        solicitudes_visibles(request.user).defer("foto_bytes"),
        uuid=uuid, estado=SolicitudCarnet.Estado.APROBADO,
    )
    resp = HttpResponse(qrlib.qr_png(_url_verificacion(request, s)), content_type="image/png")
    resp["X-Content-Type-Options"] = "nosniff"
    return resp


@login_required
def descargar_pdf(request, uuid):
    s = get_object_or_404(
        solicitudes_visibles(request.user),
        uuid=uuid, estado=SolicitudCarnet.Estado.APROBADO,
    )
    qr_bytes = qrlib.qr_png(_url_verificacion(request, s))
    pdf = generar_pdf(s, qr_bytes)
    registrar_evento("CARNET_DESCARGADO", request.user.username, f"uuid={s.uuid}")
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="carnet-{str(s.uuid)[:8]}.pdf"'
    return resp


def verificar(request, token):
    """Página pública: a la que lleva el QR. Muestra lo mínimo necesario (A.8.11/A.8.12)."""
    contexto = {"valido": False}
    if len(token) <= ISO.MAX_LONGITUD_TOKEN:
        try:
            datos = qrlib.leer_token(token)
            s = SolicitudCarnet.objects.defer("foto_bytes").filter(uuid=datos["u"]).first()
            if s:
                contexto = {
                    "valido": True,
                    "s": s,
                    "vigente": s.estado == SolicitudCarnet.Estado.APROBADO,
                }
        except signing.BadSignature:  # incluye SignatureExpired
            pass
    if not contexto["valido"]:
        registrar_evento("QR_INVALIDO", "-", f"ip={request.META.get('REMOTE_ADDR', '-')}")
    return render(request, "carnets/verificar.html", contexto)


@login_required
@permission_required("carnets.ver_auditoria", raise_exception=True)
def auditoria(request):
    ruta = settings.BASE_DIR / "logs" / "seguridad.log"
    try:
        with open(ruta, encoding="utf-8", errors="replace") as f:
            lineas = list(deque(f, maxlen=ISO.MAX_LINEAS_AUDITORIA))
    except FileNotFoundError:
        lineas = []
    lineas.reverse()  # lo más reciente primero
    return render(request, "carnets/auditoria.html", {"lineas": lineas})