import re
from io import BytesIO

from django import forms
from PIL import Image

from config import constantes_iso as ISO
from .models import SolicitudCarnet


class SolicitudForm(forms.ModelForm):
    foto = forms.FileField(
        label="Fotografía tamaño carnet",
        widget=forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png"}),
        help_text=f"JPG o PNG, máximo {ISO.MAX_TAMANO_FOTO_MB} MB.",
    )

    class Meta:
        model = SolicitudCarnet
        fields = [
            "rut", "nombres", "apellidos", "fecha_nacimiento", "email", "telefono",
            "tipo_solicitud", "sede_retiro", "observaciones",
        ]
        widgets = {
            "fecha_nacimiento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "observaciones": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # La foto es obligatoria al crear y opcional al editar
        self.fields["foto"].required = self.instance.pk is None
        self._foto_datos = None
        self._foto_mime = ""

    def clean_rut(self):
        rut = self.cleaned_data["rut"].strip().replace(".", "").upper()
        if not re.match(ISO.PATRON_RUT, rut):
            raise forms.ValidationError("RUT no válido. Ejemplo: 12345678-9")
        return rut

    def clean_foto(self):
        foto = self.cleaned_data.get("foto")
        if not foto:
            return foto
        if foto.size > ISO.MAX_TAMANO_FOTO_MB * 1024 * 1024:
            raise forms.ValidationError(f"La foto supera {ISO.MAX_TAMANO_FOTO_MB} MB.")
        datos = foto.read()
        try:
            img = Image.open(BytesIO(datos))
            formato = img.format
            img.verify()  # comprueba que el contenido realmente sea una imagen
        except Exception:
            raise forms.ValidationError("El archivo no es una imagen válida.")
        mime = Image.MIME.get(formato)
        if mime not in ISO.MIMES_FOTO_PERMITIDOS:
            raise forms.ValidationError("Formato no permitido. Use JPG o PNG.")
        self._foto_datos = datos
        self._foto_mime = mime
        return foto

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self._foto_datos:
            obj.foto_bytes = self._foto_datos
            obj.foto_mime = self._foto_mime
        if commit:
            obj.save()
        return obj