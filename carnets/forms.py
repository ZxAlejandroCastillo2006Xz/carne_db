from django import forms
from django.core.management import call_command
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import Group, User
from .seguridad import esta_bloqueado


class RegistroForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Correo electrónico")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este correo ya está registrado.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            grupo, _ = Group.objects.get_or_create(name="Solicitante")
            user.groups.add(grupo)  # rol inicial automático
        return user


class LoginSeguroForm(AuthenticationForm):
    def clean(self):
        username = self.cleaned_data.get("username", "")
        if username and esta_bloqueado(username):
            raise forms.ValidationError(
                "Cuenta bloqueada temporalmente. Intente más tarde.", code="bloqueada"
            )
        return super().clean()


ROLES_ASIGNABLES = ("Solicitante", "Operador", "Administrador")


def _opciones_rol():
    return [(n, n) for n in ROLES_ASIGNABLES]


class UsuarioCrearForm(UserCreationForm):
    """El administrador crea una cuenta (p. ej. un operador) y le asigna su rol."""

    email = forms.EmailField(required=True, label="Correo electrónico")
    rol = forms.ChoiceField(label="Rol", choices=_opciones_rol, initial="Operador")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este correo ya está registrado.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            asignar_rol(user, self.cleaned_data["rol"])
        return user


class UsuarioEditarForm(forms.ModelForm):
    rol = forms.ChoiceField(label="Rol", choices=_opciones_rol)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "is_active")
        labels = {"is_active": "Cuenta activa"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        actual = self.instance.groups.filter(name__in=ROLES_ASIGNABLES).first()
        self.fields["rol"].initial = actual.name if actual else "Solicitante"

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Este correo ya está registrado.")
        return email

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            asignar_rol(user, self.cleaned_data["rol"])
        return user


def asignar_rol(user, nombre_rol):
    """Deja al usuario con un único rol del sistema (reemplaza el anterior)."""
    if nombre_rol not in ROLES_ASIGNABLES:
        raise ValueError("Rol no válido")
    user.groups.remove(*user.groups.filter(name__in=ROLES_ASIGNABLES))
    grupo, creado = Group.objects.get_or_create(name=nombre_rol)
    if creado or not grupo.permissions.exists():
        call_command("crear_roles")  # garantiza que el rol tenga sus permisos
    user.groups.add(grupo)
