-- Usuarios del panel web (separados de `users` = portal cautivo / RADIUS)
USE logs_seguridad;

CREATE TABLE IF NOT EXISTS dashboard_users (
  id INT NOT NULL AUTO_INCREMENT,
  username VARCHAR(120) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  full_name VARCHAR(200) NULL,
  email VARCHAR(200) NULL,
  role ENUM('administrador', 'supervisor', 'usuario') NOT NULL DEFAULT 'usuario',
  permissions_json JSON NULL COMMENT 'Permisos personalizados (NULL = permisos del rol)',
  is_active TINYINT(1) NOT NULL DEFAULT 1,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  last_login_at TIMESTAMP NULL DEFAULT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_dashboard_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
