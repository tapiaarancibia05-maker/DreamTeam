-- Usuarios de red (portal cautivo / RADIUS) + vista radcheck
USE logs_seguridad;

CREATE TABLE IF NOT EXISTS users (
  ID INT NOT NULL AUTO_INCREMENT,
  Username VARCHAR(120) NOT NULL,
  Password VARCHAR(255) NOT NULL,
  Departamento VARCHAR(120) NULL,
  Cargo VARCHAR(120) NULL,
  PRIMARY KEY (ID),
  UNIQUE KEY uq_users_username (Username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DROP VIEW IF EXISTS radcheck;
CREATE VIEW radcheck AS
SELECT
  ID AS id,
  Username AS username,
  'Cleartext-Password' AS attribute,
  Password AS value,
  ':=' AS op
FROM users;
