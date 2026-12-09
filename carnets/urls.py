from django.urls import path
from . import views

app_name = "carnets"

urlpatterns = [
    path("", views.solicitudes_lista, name="lista"),
    path("nueva/", views.solicitud_crear, name="crear"),
    path("auditoria/", views.auditoria_vista, name="auditoria"),
    path("verificar/<str:token>/", views.verificar_qr, name="verificar"),
    path("<uuid:uuid>/", views.solicitud_detalle, name="detalle"),
    path("<uuid:uuid>/editar/", views.solicitud_editar, name="editar"),
    path("<uuid:uuid>/foto/", views.solicitud_foto, name="foto"),
    path("<uuid:uuid>/qr/", views.solicitud_qr, name="qr"),
    path("<uuid:uuid>/estado/", views.solicitud_cambiar_estado, name="estado"),
    path("<uuid:uuid>/pdf/", views.solicitud_pdf, name="pdf"),
    path("<uuid:uuid>/eliminar/", views.solicitud_eliminar, name="eliminar"),
]
