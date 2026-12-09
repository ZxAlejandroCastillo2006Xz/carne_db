from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import RedirectView

from cuentas import views as cuentas_views
from cuentas.forms import LoginSeguroForm

urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", auth_views.LoginView.as_view(authentication_form=LoginSeguroForm), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("registro/", cuentas_views.registro, name="registro"),
    path("usuarios/", cuentas_views.usuarios_lista, name="usuarios_lista"),
    path("usuarios/nuevo/", cuentas_views.usuario_crear, name="usuario_crear"),
    path("usuarios/<int:pk>/editar/", cuentas_views.usuario_editar, name="usuario_editar"),
    path("usuarios/<int:pk>/activar/", cuentas_views.usuario_activar, name="usuario_activar"),
    path("carnets/", include("carnets.urls")),
    path("", RedirectView.as_view(pattern_name="carnets:lista", permanent=False)),
]
