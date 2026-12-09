from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import RegistroForm, UsuarioCrearForm, UsuarioEditarForm
from .logs import registrar_evento


def registro(request):
    if request.user.is_authenticated:
        return redirect("carnets:lista")
    form = RegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        registrar_evento("REGISTRO_USUARIO", user.username, "rol=Solicitante")
        messages.success(request, "Cuenta creada. Ya puede iniciar sesión.")
        return redirect("login")
    return render(request, "cuentas/registro.html", {"form": form})


# ---------------------------------------------------------------------------
# Gestión de usuarios (solo Administrador: permisos auth.*_user)
# ---------------------------------------------------------------------------
def _rol_de(user):
    g = user.groups.first()
    return g.name if g else "Sin rol"


def _quedan_otros_admins(excluir):
    return (
        User.objects.filter(is_active=True)
        .filter(groups__name="Administrador")
        .exclude(pk=excluir.pk)
        .exists()
        or User.objects.filter(is_active=True, is_superuser=True).exclude(pk=excluir.pk).exists()
    )


@login_required
@permission_required("auth.view_user", raise_exception=True)
def usuarios_lista(request):
    usuarios = User.objects.prefetch_related("groups").order_by("username")
    rol = request.GET.get("rol", "")
    if rol:
        usuarios = usuarios.filter(groups__name=rol)
    filas = [(u, _rol_de(u)) for u in usuarios]
    return render(request, "cuentas/usuarios_lista.html", {"filas": filas, "rol_actual": rol})


@login_required
@permission_required("auth.add_user", raise_exception=True)
def usuario_crear(request):
    form = UsuarioCrearForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        registrar_evento(
            "USUARIO_CREADO", request.user.username,
            f"nuevo={user.username} rol={form.cleaned_data['rol']}",
        )
        messages.success(request, f"Usuario {user.username} creado como {form.cleaned_data['rol']}.")
        return redirect("usuarios_lista")
    return render(request, "cuentas/usuario_form.html", {"form": form, "titulo": "Nuevo usuario"})


@login_required
@permission_required("auth.change_user", raise_exception=True)
def usuario_editar(request, pk):
    u = get_object_or_404(User, pk=pk)
    if u.is_superuser and not request.user.is_superuser:
        messages.error(request, "Solo un superusuario puede modificar a otro superusuario.")
        return redirect("usuarios_lista")

    form = UsuarioEditarForm(request.POST or None, instance=u)
    es_yo = u.pk == request.user.pk
    if es_yo:  # evita auto-bloqueo: no puede quitarse el rol ni desactivarse
        form.fields["rol"].disabled = True
        form.fields["is_active"].disabled = True

    if request.method == "POST" and form.is_valid():
        rol_nuevo = form.cleaned_data["rol"]
        era_admin = u.groups.filter(name="Administrador").exists()
        if era_admin and (rol_nuevo != "Administrador" or not form.cleaned_data["is_active"]):
            if not _quedan_otros_admins(u):
                messages.error(request, "Debe existir al menos un administrador activo.")
                return render(request, "cuentas/usuario_form.html",
                              {"form": form, "titulo": f"Editar {u.username}", "u": u})
        form.save()
        registrar_evento(
            "USUARIO_EDITADO", request.user.username,
            f"usuario={u.username} rol={rol_nuevo} activo={form.cleaned_data['is_active']}",
        )
        messages.success(request, "Usuario actualizado.")
        return redirect("usuarios_lista")
    return render(request, "cuentas/usuario_form.html",
                  {"form": form, "titulo": f"Editar {u.username}", "u": u})


@login_required
@permission_required("auth.change_user", raise_exception=True)
@require_POST
def usuario_activar(request, pk):
    """Activa/desactiva una cuenta (no se borra: las solicitudes quedan protegidas)."""
    u = get_object_or_404(User, pk=pk)
    if u.pk == request.user.pk:
        messages.error(request, "No puedes desactivar tu propia cuenta.")
    elif u.is_superuser and not request.user.is_superuser:
        messages.error(request, "Solo un superusuario puede modificar a otro superusuario.")
    elif u.is_active and u.groups.filter(name="Administrador").exists() and not _quedan_otros_admins(u):
        messages.error(request, "Debe existir al menos un administrador activo.")
    else:
        u.is_active = not u.is_active
        u.save(update_fields=["is_active"])
        registrar_evento("USUARIO_ACTIVO" if u.is_active else "USUARIO_DESACTIVADO",
                         request.user.username, f"usuario={u.username}")
        messages.success(request, f"Cuenta {u.username} {'activada' if u.is_active else 'desactivada'}.")
    return redirect("usuarios_lista")
