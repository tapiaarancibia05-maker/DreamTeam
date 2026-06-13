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

Crear carpeta `docs/evidencias/eval3/` y guardar PNG:

- [ ] Panel FortiGate `/dashboard` con **Detalle clientes LAN**
- [ ] Panel Cisco `/dashboard/cisco` con puertos y `lanClients`
- [ ] Data Center `/dashboard/datacenter`
- [ ] SOC compliance `/dashboard/soc/compliance`
- [ ] SOC alertas `/dashboard/soc/alerts` (Sprint 7)
- [ ] Salida Ansible `ios_facts.yml` **o** `probe_cisco_enriched.py` / `test_cisco_forti_jump.py`
- [ ] Forti GUI: cliente switch en lan5 (opcional)
- [ ] Salida `run_security_alerts_e2e.py` (PASS)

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
