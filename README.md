# Sistema de Carnet de Identidad (Django + MariaDB)

Evaluación Sumativa Backend Django: solicitud y emisión de carnet con QR firmado, PDF con foto
incrustada desde la BD, notificación por correo y 10 controles ISO/IEC 27001:2022.

## Puesta en marcha

1. Crear la base de datos: ejecutar `scripts_sql/crear_base_datos.sql` en MariaDB (cambiar la clave).
2. Copiar `.env.example` a `.env` y completar los valores (nunca subir el `.env`).
   Para probar sin SMTP real, dejar `DJANGO_EMAIL_CONSOLA=True` (el correo se imprime en la terminal).
3. Crear el entorno e instalar dependencias:

       python -m venv venv
       venv\Scripts\Activate.ps1
       python -m pip install -r requirements.txt

4. Migrar y crear los roles:

       python manage.py migrate
       python manage.py crear_roles
       python manage.py createsuperuser
       python manage.py runserver

5. Asignar grupos desde `/admin/` (Solicitante, Operador, Administrador). El Administrador necesita "Es staff".

## Roles

| Rol | Puede |
|---|---|
| Solicitante | Crear solicitudes, ver solo las suyas, descargar su PDF/QR cuando está aprobada |
| Operador | Ver todas, editar, cambiar estado (aprueba y envía el carnet por correo) |
| Administrador | Todo lo anterior, eliminar, gestionar usuarios y grupos, ver auditoría |

Requisitos: MariaDB 10.5 o superior, Python 3.12+ y Django 5.2.
