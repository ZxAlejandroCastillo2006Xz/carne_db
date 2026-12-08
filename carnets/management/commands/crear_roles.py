from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

ROLES = {
    "Solicitante": ["add_solicitudcarnet", "view_solicitudcarnet"],
    "Operador": [
        "view_solicitudcarnet", "change_solicitudcarnet",
        "cambiar_estado_solicitud", "emitir_carnet",
    ],
    "Administrador": [
        "add_solicitudcarnet", "view_solicitudcarnet", "change_solicitudcarnet",
        "delete_solicitudcarnet", "cambiar_estado_solicitud", "emitir_carnet",
        "view_user", "add_user", "change_user", "delete_user",
        "view_group", "change_group", "view_permission",
        "ver_auditoria",
    ],
}


class Command(BaseCommand):
    help = "Crea los grupos (roles) y asigna sus permisos"

    def handle(self, *args, **options):
        for nombre, codenames in ROLES.items():
            grupo, _ = Group.objects.get_or_create(name=nombre)
            permisos = Permission.objects.filter(codename__in=codenames)
            grupo.permissions.set(permisos)
            self.stdout.write(f"{nombre}: {permisos.count()} permisos")