-- Analytics tables for FortiLink Dash (does not modify users/RADIUS tables)
USE logs_seguridad;

CREATE TABLE IF NOT EXISTS traffic_sessions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  session_id INT NULL,
  event_ts DATETIME NOT NULL,
  src_ip VARCHAR(45) NULL,
  src_name VARCHAR(120) NULL,
  src_mac VARCHAR(17) NULL,
  dst_ip VARCHAR(45) NULL,
  dst_port INT NULL,
  src_intf VARCHAR(30) NULL,
  dst_intf VARCHAR(30) NULL,
  service VARCHAR(50) NULL,
  domain VARCHAR(255) NULL,
  protocol VARCHAR(10) NULL,
  action VARCHAR(20) NULL,
  user_name VARCHAR(120) NULL,
  sent_bytes BIGINT DEFAULT 0,
  rcvd_bytes BIGINT DEFAULT 0,
  sent_pkt INT DEFAULT 0,
  rcvd_pkt INT DEFAULT 0,
  duration INT DEFAULT 0,
  policy_id INT NULL,
  raw_log TEXT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_ts_event_ts (event_ts),
  INDEX idx_ts_user (user_name),
  INDEX idx_ts_service (service),
  INDEX idx_ts_domain (domain),
  INDEX idx_ts_src_intf (src_intf),
  INDEX idx_ts_dst_ip (dst_ip)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS services_catalog (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(50) NOT NULL UNIQUE,
  category VARCHAR(50) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS domains_catalog (
  id INT AUTO_INCREMENT PRIMARY KEY,
  domain VARCHAR(255) NOT NULL UNIQUE,
  category VARCHAR(80) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS ingest_cursor (
  source_key VARCHAR(64) PRIMARY KEY,
  byte_offset BIGINT NOT NULL DEFAULT 0,
  lines_processed BIGINT NOT NULL DEFAULT 0,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT IGNORE INTO services_catalog (name, category) VALUES
  ('DNS', 'infraestructura'),
  ('HTTPS', 'navegacion'),
  ('HTTP', 'navegacion'),
  ('udp/443', 'navegacion'),
  ('udp/53', 'infraestructura'),
  ('SMTP', 'correo'),
  ('IMAP', 'correo');
