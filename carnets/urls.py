from django.urls import path
from . import views

app_name = "carnets"

urlpatterns = [
    path("", views.SolicitudLista.as_view(), name="lista"),
    path("nueva/", views.SolicitudCrear.as_view(), name="crear"),
    path("auditoria/", views.auditoria, name="auditoria"),
    path("verificar/<str:token>/", views.verificar, name="verificar"),
    path("<uuid:uuid>/", views.SolicitudDetalle.as_view(), name="detalle"),
    path("<uuid:uuid>/editar/", views.SolicitudEditar.as_view(), name="editar"),
    path("<uuid:uuid>/eliminar/", views.SolicitudEliminar.as_view(), name="eliminar"),
    path("<uuid:uuid>/estado/", views.cambiar_estado, name="estado"),
    path("<uuid:uuid>/foto/", views.foto, name="foto"),
    path("<uuid:uuid>/qr/", views.qr_imagen, name="qr"),
    path("<uuid:uuid>/pdf/", views.descargar_pdf, name="pdf"),
]