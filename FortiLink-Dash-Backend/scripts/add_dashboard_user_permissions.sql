-- Permisos personalizados por usuario del panel (JSON array). NULL = solo permisos del rol.
USE logs_seguridad;

-- La columna se agrega con seed_dashboard_admin.py si no existe (compatible MariaDB antigua).
-- ALTER TABLE dashboard_users ADD COLUMN permissions_json JSON NULL;

UPDATE dashboard_users
SET permissions_json = JSON_ARRAY(
  'dashboard:view',
  'dashboard:action',
  'analytics:view',
  'network_users:manage',
  'dashboard_users:manage',
  'fortigate:config',
  'fortigate:admin_actions'
)
WHERE role = 'administrador' AND permissions_json IS NULL;
