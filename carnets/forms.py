import re
from django import forms
from config import constantes_iso as ISO
from .models import SolicitudCarnet

_RE_RUT = re.compile(r"^\d{7,8}-[\dkK]$")


def _validar_rut_chileno(rut_str):
    rut = rut_str.strip().replace(".", "").upper()
    if not _RE_RUT.match(rut):
        return None
    cuerpo, dv = rut.split("-")
    suma = 0
    multiplo = 2
    for digito in reversed(cuerpo):
        suma += int(digito) * multiplo
        multiplo = 2 if multiplo == 7 else multiplo + 1
    resto = 11 - (suma % 11)
    dv_esperado = "0" if resto == 11 else ("K" if resto == 10 else str(resto))
    return rut if dv == dv_esperado else None


class SolicitudCarnetForm(forms.ModelForm):
    foto = forms.ImageField(
        required=True,
        label="Fotografía del titular (JPG o PNG, máx. 2 MB)",
        help_text="La imagen se almacenará en binario dentro de la base de datos.",
    )

    class Meta:
        model = SolicitudCarnet
        fields = [
            "rut",
            "nombres",
            "apellidos",
            "fecha_nacimiento",
            "email",
            "telefono",
            "tipo_solicitud",
            "sede_retiro",
        ]
        widgets = {
            "rut": forms.TextInput(attrs={"placeholder": "Ej: 12345678-9"}),
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}),
            "email": forms.EmailInput(attrs={"placeholder": "correo@ejemplo.cl"}),
            "telefono": forms.TextInput(attrs={"placeholder": "+56 9 1234 5678"}),
            "sede_retiro": forms.TextInput(attrs={"placeholder": "Ej: Sede Santiago Centro"}),
        }

    def clean_rut(self):
        rut_limpio = _validar_rut_chileno(self.cleaned_data.get("rut", ""))
        if not rut_limpio:
            raise forms.ValidationError("RUT inválido. Formato esperado: 12345678-9.")
        return rut_limpio

    def clean_foto(self):
        archivo = self.cleaned_data.get("foto")
        if not archivo:
            return archivo
        max_bytes = getattr(ISO, "MAX_BYTES_FOTO", 2 * 1024 * 1024)
        tipos_ok = getattr(ISO, "MIME_FOTOS_PERMITIDOS", ("image/jpeg", "image/png"))
        if archivo.size > max_bytes:
            raise forms.ValidationError("La fotografía excede el tamaño máximo permitido (2 MB).")
        if archivo.content_type not in tipos_ok:
            raise forms.ValidationError("Formato no permitido. Solo se aceptan imágenes JPG o PNG.")
        return archivo

    def save(self, commit=True):
        instancia = super().save(commit=False)
        archivo = self.cleaned_data.get("foto")
        if archivo:
            archivo.seek(0)
            instancia.foto_bytes = archivo.read()
            instancia.foto_mime = archivo.content_type
        if commit:
            instancia.save()
        return instancia


class CambioEstadoForm(forms.Form):
    estado = forms.ChoiceField(
        choices=SolicitudCarnet.Estado.choices,
        label="Nuevo estado del trámite",
    )
    observaciones = forms.CharField(
        required=False,
        max_length=500,
        label="Observaciones (opcional)",
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Comentarios del revisor..."}),
    )
