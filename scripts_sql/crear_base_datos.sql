-- Ejecutar como administrador de MariaDB (por ejemplo en HeidiSQL)
CREATE DATABASE IF NOT EXISTS carnet_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'carnet_user'@'localhost' IDENTIFIED BY 'CAMBIAR_ESTA_CLAVE';
GRANT ALL PRIVILEGES ON carnet_db.* TO 'carnet_user'@'localhost';
FLUSH PRIVILEGES;
