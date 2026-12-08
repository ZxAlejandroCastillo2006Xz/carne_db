# Control A.8.5 - Autenticación y sesiones
MAX_LINEAS_AUDITORIA = 200
PATRON_RUT = r"^\d{7,8}-[\dkK]$"
MAX_INTENTOS_LOGIN_FALLIDOS = 5
TIEMPO_BLOQUEO_CUENTA_SEGUNDOS = 900
LIMITE_INACTIVIDAD_SESION_SEGUNDOS = 1800

# Control A.8.24 - Criptografía
MIN_LONGITUD_PASSWORD = 12

# Control A.8.11 - Enmascaramiento de PII
CARACTERES_VISIBLES_RUT_FINAL = 4

# Control A.8.15 - Logging seguro
MAX_LONGITUD_MENSAJE_LOG = 4096

# Control A.8.12 - Fuga de datos
MAX_LONGITUD_ERROR_USUARIO = 100

# Control A.8.9 - Configuración
TIMEOUT_CONEXION_SEGUNDOS = 5

# Control A.8.28 - Validación de archivos
MAX_TAMANO_FOTO_MB = 2
MIMES_FOTO_PERMITIDOS = ("image/jpeg", "image/png")

# Control A.8.24 - QR firmado
VIGENCIA_QR_SEGUNDOS = 60 * 60 * 24 * 365 * 5   # 5 años
MAX_LONGITUD_TOKEN = 200                         # A.8.28: se rechaza todo lo más largo