# Pendientes — FortiLink Dash

> **Última conexión documentada:** 2026-06-11 (Sprint 7 alertas §9 + popup emergencia 24/7; sync informes)  
> **Entorno activo:** **solo AWS v3** — despliegue y pruebas en nube (ver `AWS_V3_OPERACION.md` § flujo)  
> **Instrucción para el LLM:** Si el usuario pregunta por *pendientes* (global o por sección), leer este archivo y responder con lo que falta según la sección correspondiente. Actualizar este archivo al cerrar cada sesión.

**Convención de orden:** los pendientes **abiertos** están listados de **menor a mayor prioridad** (🟢 → 🟡 → 🔴), agrupados por **sprint / sección**. Las secciones sin ítems abiertos aparecen al final como referencia (cerradas).

---

## Resumen ejecutivo — solo pendientes abiertos (🟢 → 🔴)

| # | Prioridad | Sprint / § | Tarea |
|---|-----------|------------|-------|
| 1 | 🟢 Baja | §7 | Producción histórica `34.192.x`: sin cambios salvo emergencia |
| 2 | 🟢 Baja | §7 | P1 cuenta vieja: `8443` EC2 antiguo, syslog TLS, rotación tokens |
| 3 | 🟢 Baja | Sprint 1 · §1 | Sincronizar permisos en sesión sin re-login (opcional) |
| 4 | 🟢 Baja | §8 Eval 3 | Ejecutar `ios_facts.yml` en campus (opcional; hay scripts Python) |
| 5 | 🟢 Baja | §8 Eval 3 | Guardar capturas para informe PDF (checklist en `docs/EVAL3_INFORME_EXPORT.md`) |
| 6 | 🟢 Baja | §8 Eval 3 | Exportar PDF desde informe v2 (Word ya en escritorio) |
| 7 | 🟢 Baja | §5 | Mantener FreeRADIUS SQL tras `integrate-lab.sh` (solo si se usa lab local) |
| 8 | 🟡 Media | Sprint 1 · §2 | Segundo usuario de prueba (varios PCs) |
| 9 | 🟡 Media | Sprint 1 · §2 | Confirmar captive portal con tráfico RADIUS real desde Forti |
| 10 | 🟡 Media | §5 | Login cautivo en **todas** las LANs (`lan`–`lan5`) — prueba física PC |
| 11 | 🟡 Media | Sprint 3 · §4 | Desbloqueo usuario cautivo desde auditoría (UI + `reactivate`) |
| 12 | 🟡 Media | Sprint 3 · §4 | Integración FortiGate lab `192.168.1.101` (solo si VMs on) |
| 13 | 🟡 Media | Sprint 3 · §4 / §9 | Reglas automáticas mal uso (V1, V3, V4, V6; parcial V2 en Sprint 7) |
| ~~14~~ | ~~🔴 Alta~~ | **Sprint 7 · §9** | ~~MVP alertas V2+V5~~ ✅ 2026-06-11 (timer E2E AWS pendiente) |

**Hecho recientemente:** **Sprint 7** — popup + sirena sincronizados en AWS; Silenciar solo corta audio; `seed_test_security_alert.py`. Antes: timer systemd, E2E docs (2026-06-11).

**Sprints cerrados:** Sprint 1–3 (núcleo), Sprint 7 (§9 MVP), tag v3.0.0, Cisco panel AWS.

---

## Pendientes abiertos por sprint (menor → mayor prioridad)

### §7 — Producción AWS / release v3.0

| Pri | Estado | Tarea |
|-----|--------|-------|
| 🟢 | [ ] | Producción histórica `34.192.x`: sin cambios salvo emergencia |
| 🟢 | [ ] | P1 históricos (cuenta vieja): puerto `8443` desde EC2 antiguo, syslog TLS, rotación tokens |

**Hecho:** AWS v3 recreada; tag `v3.0.0` (`f0da289`); `RELEASE_v3.0.0.md`; deploy smoke/full OK.

---

### Sprint 1 — Usuarios panel y red (§1 + §2)

#### §1 — Usuarios del dashboard

| Pri | Estado | Tarea |
|-----|--------|-------|
| 🟢 | [ ] | Sincronizar permisos en sesión sin re-login forzado (refresh token o aviso «permisos actualizados») |

**Hecho:** JWT, RBAC, CRUD, atribuciones, activo/inactivo, guard último admin, deploy AWS toggles (2026-06-03).

#### §2 — Usuarios de red (cautivo / RADIUS)

| Pri | Estado | Tarea |
|-----|--------|-------|
| 🟡 | [ ] | Segundo usuario de prueba si hay varios PCs con credenciales distintas |
| 🟡 | [ ] | Confirmar login captive portal con tráfico RADIUS real (`auth-path=enable`) |

**Hecho:** CRUD `/api/users`, UI usuarios red, `users.is_active` + `radcheck` filtrada (Sprint 1).

---

### §8 — Evaluación 3 (entrega académica)

| Pri | Estado | Tarea |
|-----|--------|-------|
| 🟢 | [ ] | Instalar Ansible y ejecutar `ios_facts.yml` (opcional; evidencia con scripts Python) |
| 🟢 | [x] | Informe final texto v2 (`docs/INFORME_FINAL_FORTILINK_DASH_v2.md` + `.docx` escritorio) |
| 🟢 | [ ] | Guardar capturas en `docs/evidencias/eval3/` (checklist `docs/EVAL3_INFORME_EXPORT.md`) |
| 🟢 | [ ] | Exportar PDF final (Word v2 o pandoc) |

**Hecho:** 2960 lan5, Ansible/pyATS en repo, plan NETCONF, baseline Telnet, borrador Partes I–III, UI `/dashboard/cisco` AWS (2026-06-11).

---

### §5 — Portal cautivo / FortiGate

| Pri | Estado | Tarea |
|-----|--------|-------|
| 🟢 | [ ] | Mantener FreeRADIUS SQL module tras `integrate-lab.sh` (solo lab local `.112`) |
| 🟡 | [ ] | Confirmar login cautivo en **todas** las LANs desde PC real — checklist `deploy/aws-backup/CAPTIVE_LAN_CHECKLIST.md` |

**Hecho:** RADIUS AWS OK, `FL_RADIUS_CP`, scripts cautivo, `verify_captive_all_lans.py` (API), fix interfaz `lan` (2026-06-03).

---

### Sprint 3 (evolutivo) — §4 Bloqueo mal uso

| Pri | Estado | Tarea |
|-----|--------|-------|
| 🟡 | [ ] | Desbloqueo usuario cautivo desde auditoría (UI liberar + `reactivate`) |
| 🟡 | [ ] | Integración FortiGate **lab** `192.168.1.101` si se reencenden VMs |
| 🟡 | [ ] | Reglas **automáticas** (umbrales bandwidth, RADIUS fallidos, horario) — compartido con **§9** |

**Hecho (núcleo Sprint 3):** API IP/URL/MAC, `enforce`, `blocked_devices`, auditoría, UI SOC/Analytics, `docs/MISUSE_BLOCKING.md` (2026-06-03).

---

### Sprint 7 — §9 Alertas de violación de seguridad (MVP ✅ 2026-06-11)

> Diseño: `docs/NETWORK_SECURITY_ALERTS.md`. Reglas activas: **V2** (pico tráfico `traffic_sessions`), **V5** (compliance &lt; `ALERT_COMPLIANCE_MIN_PCT`).

| Pri | Estado | Tarea |
|-----|--------|-------|
| 🔴 | [x] | Tabla RDS `security_alerts` + `migrate_security_alerts.py` |
| 🔴 | [x] | Job `evaluate_security_alerts.py` + `POST /api/soc/alerts/evaluate` |
| 🔴 | [x] | API: `GET /alerts`, `GET /summary`, `PATCH /{id}`, `POST /{id}/enforce` (`soc:view` / `soc:action`) |
| 🔴 | [x] | UI `/dashboard/soc/alerts`, filtros, badge subnav, reconocer/bloquear |
| 🔴 | [x] | Popup emergencia 24/7 + sirena (`SecurityAlertWatchdog`) |
| 🟡 | [x] | Timer **systemd** en EC2 (`fortilink-security-alerts.timer`, cada 10 min; instalar con deploy o `setup-security-alerts-timer.sh`) |
| 🟡 | [x] | Prueba **E2E** documentada en AWS (`docs/SECURITY_ALERTS_E2E_AWS.md`, `run_security_alerts_e2e.py`) |
| 🟡 | [ ] | Reglas **V1, V3, V4, V6** (URL bloqueada, RADIUS fallidos, horario, MAC nueva) |
| 🟡 | [ ] | Confirmar syslog incluye eventos para V1/V3 |
| 🟢 | [x] | Actualizar `MANUAL_USUARIO_FORTILINK_DASH.md` §7.3 alertas |
| 🟢 | [ ] | **Evolutivo:** reemplazar sirena WAV sintética por archivo de alarma personalizado |

---

## Secciones cerradas (referencia)

### §6 — Lab v2 (infraestructura) ✅

Sin pendientes abiertos. VMs `.109`–`.112` apagadas; referencia `LAB_V2.md`. Hecho: deploy lab, auth RBAC, `setup-mariadb-autostart.sh`, `LAB_STACK.md`.

### Sprint 2 — §3 Navegación e inicio ✅ (2026-06-03)

Sin pendientes. `route-permissions.ts`, landing por permisos, middleware, `docs/NAVIGATION_PERMISSIONS.md`.

### Sprint 1 / Sprint 3 — ítems ya cerrados (checklist)

| Sprint | § | Cerrado |
|--------|---|---------|
| 1 | §1 | Activo/inactivo panel, último admin, deploy AWS |
| 1 | §2 | Activo/inactivo red, migración `is_active` RDS |
| 2 | §3 | Navegación RBAC completa |
| 3 | §4 | Bloqueo IP/URL/MAC, enforce, auditoría, analytics |
| — | §7 | Tag v3.0.0, release notes |
| — | §8 | Repo Ansible/pyATS, panel Cisco AWS, informe borrador GitHub |
| 7 | §9 | MVP alertas V2+V5, API, UI alerts, popup+sirena validado AWS (2026-06-11) |

---

## Detalle histórico por sección (hecho + contexto)

<details>
<summary>§1 — Usuarios del dashboard (expandido)</summary>

- Login JWT, `dashboard_users`, RBAC, CRUD, atribuciones, lab `.109`/`.110`.
- Sprint 1 desplegado en AWS (2026-06-03).

</details>

<details>
<summary>§2 — Usuarios de red (expandido)</summary>

- CRUD `/api/users`, UI CSV, FreeRADIUS `.110` → MariaDB `.112`.

</details>

<details>
<summary>§4 — Bloqueo mal uso núcleo (expandido)</summary>

- `POST /api/soc/blocks/enforce`, `blocked_devices`, tabs MAC/Auditoría, bloqueo desde Analytics.

</details>

<details>
<summary>§5 — Portal cautivo hecho (expandido)</summary>

- RADIUS `34.231.132.86`, `diagnose test authserver` OK, `CAPTIVE_RADIUS_MAP.md`, `verify_captive_all_lans.py`.

</details>

---

## Historial de actualización

| Fecha | Notas |
|-------|--------|
| 2026-06-11 | Sirena popup validada AWS; Silenciar solo audio; seed_test_security_alert.py. |
| 2026-06-11 | **Sprint 7** §9 alertas MVP + popup emergencia; sync informes. |
| 2026-06-11 | Reorden pendientes 🟢→🔴 por sprint; Cisco panel AWS; informes v1.3–v1.4. |
| 2026-06-11 | Cisco panel AWS online (jump Forti); `lanClients` + `directLanClients`; dedup lan5. |
| 2026-06-06 | SOC: fix MAC 6.2, API `/blocks/macs`, comentarios IP/MAC, FP4-LAN, manual v1.2. |
| 2026-06-04 | Nueva **§9** — alertas violación red (diseño MVP). |
| 2026-06-03 | Tag `v3.0.0` → `f0da289`; Sprints 1–3 cerrados en AWS. |
| 2026-06-03 | Informe técnico `docs/documentacion-tecnica/`; manuales GitHub. |
| 2026-06-01 | Cisco 2960 lan5; §8 Eval 3 creado. |
| 2026-06-02 | Archivo creado; auth RBAC lab. |
| 2026-05-22 | Lab v2 stack (BITACORA). |
