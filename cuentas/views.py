from django.contrib import messages
from django.shortcuts import redirect, render
from .forms import RegistroForm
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