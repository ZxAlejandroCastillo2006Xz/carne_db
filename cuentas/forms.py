from django import forms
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