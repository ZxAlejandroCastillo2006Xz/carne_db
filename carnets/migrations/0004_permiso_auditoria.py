from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("carnets", "0003_fechas_motor_bd"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="solicitudcarnet",
            options={
                "permissions": [
                    ("cambiar_estado_solicitud", "Puede cambiar el estado del trámite"),
                    ("emitir_carnet", "Puede emitir credenciales"),
                    ("ver_auditoria", "Puede ver los registros de auditoría"),
                ]
            },
        ),
    ]
