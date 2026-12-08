import uuid
from django.conf import settings
from django.db import models
from .utils import enmascarar_email, enmascarar_rut


class SolicitudCarnet(models.Model):
    class Tipo(models.TextChoices):
        PRIMERA = "PRIMERA", "Primera emisión"
        RENOVACION = "RENOVACION", "Renovación"
        DUPLICADO = "DUPLICADO", "Duplicado"

    class Estado(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        VALIDACION = "VALIDACION", "En validación"
        APROBADO = "APROBADO", "Aprobado"
        RECHAZADO = "RECHAZADO", "Rechazado"

    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    solicitante = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="solicitudes"
    )
    rut = models.CharField("RUT / Documento", max_length=12)
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    fecha_nacimiento = models.DateField()
    email = models.EmailField()
    telefono = models.CharField(max_length=20, blank=True)
    tipo_solicitud = models.CharField(max_length=12, choices=Tipo.choices)
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PENDIENTE)
    sede_retiro = models.CharField(max_length=100)
    observaciones = models.TextField(blank=True)

    # Foto guardada como bytes reales en la tabla (LONGBLOB en MariaDB / TiDB)
    foto_bytes = models.BinaryField(editable=True, null=True, blank=True)
    foto_mime = models.CharField(max_length=30, blank=True)

    # Fechas compatibles con MariaDB, MySQL y TiDB Cloud
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_modificacion = models.DateTimeField(auto_now=True)

    class Meta:
        permissions = [
            ("cambiar_estado_solicitud", "Puede cambiar el estado del trámite"),
            ("emitir_carnet", "Puede emitir credenciales"),
            ("ver_auditoria", "Puede ver los registros de auditoría"),
        ]

    def __str__(self):
        return f"Solicitud {self.uuid} - {self.rut}"

    @property
    def rut_enmascarado(self):
        return enmascarar_rut(self.rut)

    @property
    def email_enmascarado(self):
        return enmascarar_email(self.email)
