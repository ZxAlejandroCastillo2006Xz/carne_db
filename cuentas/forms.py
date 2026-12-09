from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import Group, User

ROLES_DISPONIBLES = [
    ("Solicitante", "Solicitante"),
    ("Operador", "Operador"),
    ("Administrador", "Administrador"),
]


class LoginSeguroForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})


class RegistroForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Correo electrónico")
    first_name = forms.CharField(required=True, max_length=150, label="Nombres")
    last_name = forms.CharField(required=True, max_length=150, label="Apellidos")

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        if commit:
            user.save()
            grupo, _ = Group.objects.get_or_create(name="Solicitante")
            user.groups.add(grupo)
        return user


class UsuarioCrearForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Correo electrónico")
    first_name = forms.CharField(required=True, max_length=150, label="Nombres")
    last_name = forms.CharField(required=True, max_length=150, label="Apellidos")
    rol = forms.ChoiceField(choices=ROLES_DISPONIBLES, label="Rol asignado")

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "rol", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        rol_nombre = self.cleaned_data["rol"]
        user.is_staff = rol_nombre == "Administrador"
        if commit:
            user.save()
            grupo, _ = Group.objects.get_or_create(name=rol_nombre)
            user.groups.set([grupo])
        return user


class UsuarioEditarForm(forms.ModelForm):
    email = forms.EmailField(required=True, label="Correo electrónico")
    first_name = forms.CharField(required=True, max_length=150, label="Nombres")
    last_name = forms.CharField(required=True, max_length=150, label="Apellidos")
    rol = forms.ChoiceField(choices=ROLES_DISPONIBLES, label="Rol asignado")

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "is_active")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            g = self.instance.groups.first()
            if g:
                self.fields["rol"].initial = g.name

    def save(self, commit=True):
        user = super().save(commit=False)
        rol_nombre = self.cleaned_data["rol"]
        if not user.is_superuser:
            user.is_staff = rol_nombre == "Administrador"
        if commit:
            user.save()
            grupo, _ = Group.objects.get_or_create(name=rol_nombre)
            user.groups.set([grupo])
        return user
