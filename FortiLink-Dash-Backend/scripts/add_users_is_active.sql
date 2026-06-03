-- Activo/inactivo para usuarios de red (portal cautivo / RADIUS)
USE logs_seguridad;

ALTER TABLE users
  ADD COLUMN IF NOT EXISTS is_active TINYINT(1) NOT NULL DEFAULT 1
  COMMENT '0 = no autentica en RADIUS';

DROP VIEW IF EXISTS radcheck;
CREATE VIEW radcheck AS
SELECT
  ID AS id,
  Username AS username,
  'Cleartext-Password' AS attribute,
  Password AS value,
  ':=' AS op
FROM users
WHERE COALESCE(is_active, 1) = 1;
