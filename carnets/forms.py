from django import forms
from .models import SolicitudCarnet
from .utils import normalizar_rut, validar_foto, validar_rut


class SolicitudCarnetForm(forms.ModelForm):
    foto = forms.ImageField(
        required=True,
        label="Fotografía del titular (JPG o PNG, máx. 2 MB)",
        help_text="La imagen se almacenará de forma segura en la base de datos.",
    )

    class Meta:
        model = SolicitudCarnet
        fields = [
            "rut",
            "nombres",
            "apellidos",
            "correo",
            "carrera_o_cargo",
            "institucion",
        ]
        widgets = {
            "rut": forms.TextInput(attrs={"placeholder": "Ej: 12.345.678-9"}),
            "nombres": forms.TextInput(attrs={"placeholder": "Nombres completos"}),
            "apellidos": forms.TextInput(attrs={"placeholder": "Apellidos completos"}),
            "correo": forms.EmailInput(attrs={"placeholder": "correo@ejemplo.cl"}),
            "carrera_o_cargo": forms.TextInput(attrs={"placeholder": "Ej: Ingeniería en Informática"}),
            "institucion": forms.TextInput(attrs={"placeholder": "Ej: INACAP"}),
        }

    def clean_rut(self):
        rut = self.cleaned_data.get("rut", "")
        rut_limpio = normalizar_rut(rut)
        if not validar_rut(rut_limpio):
            raise forms.ValidationError("El RUT ingresado no es válido.")
        return rut_limpio

    def clean_foto(self):
        archivo = self.cleaned_data.get("foto")
        if archivo:
            validar_foto(archivo)
        return archivo

    def save(self, commit=True):
        instancia = super().save(commit=False)
        archivo = self.cleaned_data.get("foto")
        if archivo:
            archivo.seek(0)
            instancia.foto_binaria = archivo.read()
            instancia.foto_tipo = archivo.content_type
        if commit:
            instancia.save()
        return instancia


class CambioEstadoForm(forms.Form):
    estado = forms.ChoiceField(
        choices=SolicitudCarnet.ESTADOS,
        label="Nuevo estado del trámite",
    )
    observacion = forms.CharField(
        required=False,
        max_length=300,
        label="Observación (opcional)",
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Motivo o comentario..."}),
    )
