# Evaluación 3 — Exportar informe PDF

Guía para cerrar el entregable académico desde la documentación ya en GitHub.

## Contenido base (Markdown en repo)

| Parte | Archivo |
|-------|---------|
| **Informe final consolidado v2** | `docs/INFORME_FINAL_FORTILINK_DASH_v2.md` (supersede Word escritorio) |
| I | `docs/documentacion-tecnica/01-descripcion-y-gestion.md` |
| II | `docs/documentacion-tecnica/02-entorno-servicios-e-infraestructura.md` |
| III | `docs/documentacion-tecnica/03-arquitectura-e-integracion.md` |
| Anexo automatización | `docs/EVALUACION3_AUTOMATION.md` |
| Anexo alertas §9 | `docs/SECURITY_ALERTS_E2E_AWS.md` |
| Anexo Cisco AWS | `docs/CISCO_AWS_FORTI_JUMP.md` |

Manuales: `MANUAL_USUARIO_FORTILINK_DASH.md`, `MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md`.

## Capturas obligatorias (checklist)

Crear carpeta `docs/evidencias/eval3/` y guardar PNG según **§12** de `INFORME_FINAL_FORTILINK_DASH_v2.md`:

| ID | Archivo | Qué capturar |
|----|---------|--------------|
| C-01 | `01-login.png` | `/login` — formulario y URL AWS |
| C-02 | `02-fortigate-clientes-lan.png` | `/dashboard` — Detalle clientes LAN (lan5 = solo switch) |
| C-03 | `03-datacenter.png` | `/dashboard/datacenter` — topología |
| C-04 | `04-cisco-lanclients.png` | `/dashboard/cisco` — puertos + `lanClients` |
| C-05 | `05-analytics.png` | `/dashboard/analytics` — KPIs y gráficos |
| C-06 | `06-soc-compliance.png` | `/dashboard/soc/compliance` |
| C-08 | `08-soc-alerts.png` | `/dashboard/soc/alerts` — listado alertas |
| C-09 | `09-popup-emergencia.png` | Popup rojo tras `seed_test_security_alert.py` |
| C-12 | `12-cisco-jump-terminal.png` | Terminal: `test_cisco_forti_jump.py` o `probe_cisco_enriched.py` OK |
| C-17 | `17-e2e-alertas-pass.png` | Terminal: `run_security_alerts_e2e.py` PASS |

**Recomendadas:** C-07 bloqueos, C-11 timer systemd, C-16 smoke PASS.  
**Opcionales:** C-10 AWS consola, C-13 cautivo, C-14 Ansible, C-15 Forti GUI.

En Word: buscar `CAPTURA C-XX` en el informe e insertar la imagen **debajo** de cada bloque.

## Exportar a PDF

### Opción A — VS Code / Cursor

1. Instalar extensión **Markdown PDF** (yzane) o **Markdown Preview Enhanced**.
2. Abrir cada Parte I–III → Preview → Export PDF.
3. Unir PDFs con [ilovepdf.com/merge](https://www.ilovepdf.com/merge_pdf) o Adobe.

### Opción B — Pandoc (línea de comandos)

```powershell
cd "docs"
pandoc INFORME_FINAL_FORTILINK_DASH_v2.md -o "C:\Users\tapia\Desktop\SDN Informes\Informes en Word\INFORME_FINAL_FORTILINK_DASH_v2.docx" --toc -V lang=es
# PDF completo (informe v2 + Partes I-III):
pandoc INFORME_FINAL_FORTILINK_DASH_v2.md documentacion-tecnica/01-descripcion-y-gestion.md documentacion-tecnica/02-entorno-servicios-e-infraestructura.md documentacion-tecnica/03-arquitectura-e-integracion.md -o ../FortiLink_Dash_Informe_Tecnico.pdf --toc -V lang=es
```

### Opción C — Entrega por enlace GitHub

Rama `lab-v2`, carpeta `docs/documentacion-tecnica/` — válido si la rúbrica acepta repositorio + capturas en `docs/evidencias/eval3/`.

## Portada sugerida

- **Proyecto:** FortiLink Dash  
- **Asignatura:** SDN / Conectividad y Redes  
- **Equipo:** DreamTeam  
- **Versión:** AWS v3 + Sprint 7 (2026-06)  
- **URLs:** frontend `32.192.129.186:3000`, API `34.231.132.86:8000`

## Tras exportar

Marcar en `PENDIENTES.md` §8: capturas y PDF como hechos.
