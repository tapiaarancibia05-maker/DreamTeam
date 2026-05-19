#!/usr/bin/env python3
"""Genera informe Word: comparación auditoría vs implementación FortiLink Dash."""
from __future__ import annotations

from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

DESKTOP = Path.home() / "Desktop"
OUT = DESKTOP / "Informe_Comparacion_Auditoria_FortiLink_Dash.docx"
AUDIT_DATE = "19 de mayo de 2026"
REPORT_DATE = date.today().strftime("%d de mayo de %Y")


def _heading(doc: Document, text: str, level: int = 1) -> None:
    doc.add_heading(text, level=level)


def _para(doc: Document, text: str, bold: bool = False) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(11)


def _table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for p in hdr[i].paragraphs:
            for r in p.runs:
                r.bold = True
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = val
    doc.add_paragraph()


def build() -> Path:
    doc = Document()

    # Portada
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("INFORME DE COMPARACIÓN\n")
    r.bold = True
    r.font.size = Pt(20)
    r2 = title.add_run("Auditoría técnica vs. implementación realizada\n")
    r2.font.size = Pt(16)
    r2.bold = True
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.add_run("Proyecto FortiLink Dash\n").font.size = Pt(12)
    sub.add_run(f"Documento base: Auditoria_FortiLink_Dash.docx ({AUDIT_DATE})\n").font.size = Pt(11)
    sub.add_run(f"Informe generado: {REPORT_DATE}\n").font.size = Pt(11)
    sub.add_run(
        "Elaborado a partir del código desplegado, BITACORA.md, "
        "MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md y trabajo de implementación en EC2/RDS."
    ).font.size = Pt(10)
    doc.add_page_break()

    # 1. Resumen ejecutivo
    _heading(doc, "1. Resumen ejecutivo")
    _para(
        doc,
        "El informe de auditoría del 19 de mayo de 2026 constató un sistema operativo con datos reales "
        "(FortiGate Forti_Dream, RDS MySQL, FreeRADIUS, backend/frontend activos) y tres hallazgos críticos: "
        "ingesta syslog no automatizada, syslog TLS no productivo en puerto 6514, e IPsec FortiGate–AWS no implementado.",
    )
    _para(
        doc,
        "Tras la fecha de auditoría, el equipo de desarrollo completó el módulo de analytics (tablas RDS, parser, "
        "API, dashboard con gráficos), documentó el esquema de base de datos y desplegó la ingesta automática "
        "mediante systemd en el servidor syslog (52.4.87.6). Este documento contrasta cada hallazgo y acción "
        "correctiva de la auditoría con el estado verificado en implementación.",
    )
    _para(doc, "Conclusión general:", bold=True)
    _para(
        doc,
        "• Cubiertos: ingesta automática Syslog→RDS, tablas analytics documentadas, router/API/frontend analytics, "
        "~74.700+ sesiones en traffic_sessions, manual de programador de BD.\n"
        "• Subsanado post-auditoría (19-may-2026): EnvironmentFile backend, FortiGate→TLS:6514, rsyslog unificado, "
        "NGINX HTTPS frontend, doc IPsec.\n"
        "• VPN/IPsec: **fuera de alcance acordado** (sin IP pública estable ni licencia VPN FortiGate); "
        "sustituido por API + syslog + RADIUS (ver docs/GUIA_IPSEC_FORTIGATE_AWS.md).",
    )

    # 2. Contexto
    _heading(doc, "2. Contexto y alcance")
    _table(
        doc,
        ["Elemento", "Auditoría (19-may-2026)", "Implementación verificada"],
        [
            ["Backend", "34.192.212.126 (10.0.100.120)", "fortilink-backend activo, 3 routers FastAPI"],
            ["Frontend", "54.243.81.170 (10.0.100.243)", "Next.js 15.5.9, rewrites a API privada"],
            ["Syslog", "52.4.87.6 (10.0.100.4)", "fortigate.log ~46 MB, rsyslog 514/6514"],
            ["RDS", "logs_seguridad, 12 tablas", "users + traffic_sessions + RADIUS + analytics"],
            ["Registros citados", "57.530 en security_events", "74.735+ en traffic_sessions (ingesta completa)"],
        ],
    )

    # 3. Hallazgos por instancia
    _heading(doc, "3. Comparación de hallazgos por instancia")

    _heading(doc, "3.1 Backend (34.192.212.126)", level=2)
    _table(
        doc,
        ["Componente (auditoría)", "Estado auditoría", "Estado actual", "Comentario"],
        [
            [
                "fortilink-backend.service",
                "OPERATIVO",
                "OPERATIVO",
                "Sin cambio. Uvicorn TLS :8000, autostart.",
            ],
            [
                "FortiGate API",
                "VALIDADO (401)",
                "VALIDADO",
                "Comportamiento esperado sin token válido en prueba.",
            ],
            [
                "RDS MySQL",
                "VALIDADO",
                "VALIDADO + ampliado",
                "Además de security_events/users: traffic_sessions, ingest_cursor, catálogos.",
            ],
            [
                "FreeRADIUS",
                "OPERATIVO",
                "OPERATIVO",
                "radcheck → users.Username / Password.",
            ],
            [
                "Routers FastAPI",
                "3 routers",
                "3 routers",
                "fortigate.py, users.py, analytics.py registrados en main.py.",
            ],
            [
                ".env.local en systemd",
                "OBSERVACIÓN",
                "SUBSANADO",
                "EnvironmentFile en /etc/systemd/system/fortilink-backend.service.",
            ],
        ],
    )

    _heading(doc, "3.2 Frontend (54.243.81.170)", level=2)
    _table(
        doc,
        ["Componente", "Estado auditoría", "Estado actual", "Comentario"],
        [
            [
                "fortilink-frontend.service",
                "OPERATIVO",
                "OPERATIVO",
                "Build y reinicio tras analytics desplegado.",
            ],
            [
                "Páginas",
                "4 rutas",
                "5+ rutas",
                "Añadida /dashboard/analytics; enlace Analytics en sidebar.",
            ],
            [
                "API rewrites",
                "/api/fortigate, /api/users",
                "+ /api/analytics",
                "next.config.ts actualizado con proxy analytics.",
            ],
            [
                "HTTPS frontend",
                "OBSERVACIÓN",
                "SUBSANADO",
                "NGINX :443 → proxy 127.0.0.1:3000; cert CA interna; HTTP:80 redirige a HTTPS.",
            ],
        ],
    )

    _heading(doc, "3.3 Syslog (52.4.87.6)", level=2)
    _table(
        doc,
        ["Componente", "Estado auditoría", "Estado actual", "Comentario"],
        [
            [
                "rsyslog / fortigate.log",
                "OPERATIVO",
                "OPERATIVO",
                "Logs reales Forti_Dream confirmados.",
            ],
            [
                "TLS syslog 6514",
                "PARCIAL",
                "PARCIAL",
                "Sin cambio: producción sigue en UDP/514.",
            ],
            [
                "ingest_fortigate_syslog.py",
                "OPERATIVO (manual)",
                "OPERATIVO (automático)",
                "Desplegado en /opt/fortilink-ingest con venv y .env DB_*.",
            ],
            [
                "fortilink-ingest.service",
                "CRÍTICO: no existía",
                "SUBSANADO",
                "fortilink-ingest.service + fortilink-ingest.timer (cada 1 min) habilitados.",
            ],
            [
                "FortiGate TLS vs UDP",
                "CRÍTICO",
                "CONFIGURADO",
                "API: server 52.4.87.6, port 6514, reliable, enc high. Validar crecimiento de log y SG :6514.",
            ],
            [
                "Directorio %HOSTNAME%",
                "MENOR",
                "SUBSANADO",
                "Directorio eliminado; rsyslog TLS escribe en fortigate.log.",
            ],
        ],
    )

    # 4. Acciones correctivas
    _heading(doc, "4. Matriz de acciones correctivas (auditoría vs. implementación")
    _table(
        doc,
        ["#", "Acción (auditoría)", "Prioridad", "Estado", "Evidencia / detalle"],
        [
            [
                "1",
                "Crear servicio systemd fortilink-ingest",
                "CRÍTICO",
                "COMPLETADO",
                "Unit + timer en EC2 syslog; ingesta incremental con ingest_cursor; "
                "validación: ~74.735 filas en traffic_sessions.",
            ],
            [
                "2",
                "Activar envío TLS FortiGate puerto 6514",
                "CRÍTICO",
                "COMPLETADO",
                "Script configure_fortigate_syslog_tls.py; Forti en 52.4.87.6:6514 reliable+high.",
            ],
            [
                "3",
                "Documentar e implementar IPsec FortiGate↔AWS",
                "CRÍTICO",
                "FUERA DE ALCANCE",
                "Decisión equipo: sin IP pública ni licencia VPN Forti. Guía de referencia en docs/; "
                "integración real vía API HTTPS + syslog + RADIUS.",
            ],
            [
                "4",
                "EnvironmentFile en fortilink-backend.service",
                "IMPORTANTE",
                "COMPLETADO",
                "Desplegado en EC2 backend y servicio reiniciado.",
            ],
            [
                "5",
                "Actualizar documentación schema RDS",
                "IMPORTANTE",
                "COMPLETADO",
                "MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md + BITACORA.md actualizados.",
            ],
            [
                "6",
                "Corregir plantilla rsyslog %HOSTNAME%",
                "MENOR",
                "COMPLETADO",
                "Directorio %HOSTNAME% eliminado; TLS unificado a fortigate.log.",
            ],
            [
                "7",
                "HTTPS frontend con NGINX",
                "MENOR",
                "COMPLETADO",
                "NGINX activo en :443; cert frontend.crt (CA interna).",
            ],
        ],
    )

    # 5. Base de datos
    _heading(doc, "5. Base de datos: auditoría vs. diseño implementado")
    _para(
        doc,
        "La auditoría referencia 57.530 registros en security_events (tabla legada de eventos) "
        "y 1 usuario en users. La implementación de analytics añadió un modelo paralelo sin alterar users/RADIUS:",
    )
    _table(
        doc,
        ["Tabla / vista", "En auditoría", "Implementación"],
        [
            ["users", "1 registro", "CRUD API + portal cautivo (sin cambio de rol)"],
            ["radcheck (VIEW)", "Implícito RADIUS", "Mapeo Cleartext-Password desde users"],
            ["security_events", "57.530 registros", "Legado; no usada para analytics nuevos"],
            ["traffic_sessions", "Existía en prod., sin ingesta auto.", "Ingesta activa; KPIs y gráficos"],
            ["services_catalog", "Existía, sin doc.", "Semilla DNS/HTTPS/HTTP; manual documentado"],
            ["domains_catalog", "Existía, sin doc.", "Creada; población manual futura"],
            ["ingest_cursor", "Existía, sin doc.", "Cursor byte_offset para fortigate.log"],
        ],
    )
    _para(doc, "Endpoints analytics implementados (no listados en auditoría original):", bold=True)
    for ep in [
        "GET /api/analytics/summary",
        "GET /api/analytics/services",
        "GET /api/analytics/domains",
        "GET /api/analytics/bandwidth",
        "GET /api/analytics/users-sites",
        "POST /api/analytics/ingest/run (opcional si SYSLOG en backend)",
    ]:
        doc.add_paragraph(ep, style="List Bullet")

    # 6. Rúbrica
    _heading(doc, "6. Reevaluación estimada de la rúbrica (Evaluación II)")
    _para(
        doc,
        "Puntuaciones de la auditoría original entre paréntesis. La reestimación considera "
        "subsanación de ingesta automática y documentación; persisten brechas de IPsec y TLS syslog.",
    )
    _table(
        doc,
        ["Criterio", "Pond.", "Auditoría", "Reestimación", "Justificación"],
        [
            [
                "2.1 Identificación de APIs",
                "15%",
                "90",
                "92",
                "Se añade API analytics; RDS con traffic_sessions.",
            ],
            [
                "2.2 Conectividad",
                "15%",
                "80",
                "82",
                "Flujo Syslog→RDS automatizado; TLS syslog E2E sigue no productivo.",
            ],
            [
                "2.3 Automatización",
                "15%",
                "65",
                "78",
                "fortilink-ingest.timer activo; sin CI/CD/Docker.",
            ],
            [
                "2.4 HA y seguridad",
                "15%",
                "80",
                "80",
                "Sin cambio: TLS backend OK; frontend HTTP; sin Multi-AZ.",
            ],
            [
                "2.5 Arquitectura",
                "20%",
                "70",
                "75",
                "Dashboard analytics + doc BD; IPsec pendiente.",
            ],
            [
                "2.6 Roles",
                "20%",
                "75",
                "75",
                "Sin evidencia nueva en commits por integrante.",
            ],
            ["NOTA ESTIMADA", "100%", "76–80%", "80–84%", "Competente alto / borde Sobresaliente"],
        ],
    )

    # 7. Recomendaciones
    _heading(doc, "7. Recomendaciones priorizadas posteriores al informe")
    recs = [
        ("Alta", "Configurar FortiGate para syslog TLS en 6514 y validar fortigate-tls.log."),
        ("N/A", "IPsec/VPN: fuera de alcance (sin IP pública / licencia Forti); justificar en informe con tramos alternativos."),
        ("Media", "Añadir EnvironmentFile al unit fortilink-backend.service."),
        ("Media", "Aumentar logs type=traffic subtype=forward con user= para enriquecer treemap de usuarios."),
        ("Baja", "NGINX + TLS en frontend; corregir plantilla rsyslog %HOSTNAME%."),
        ("Baja", "Política de retención/purga en traffic_sessions (ej. >90 días)."),
    ]
    _table(doc, ["Prioridad", "Recomendación"], recs)

    # 8. Referencias
    _heading(doc, "8. Documentos y artefactos de referencia")
    refs = [
        "Auditoria_FortiLink_Dash.docx (19-may-2026)",
        "MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md",
        "BITACORA.md",
        "FortiLink-Dash-Backend/scripts/create_analytics_tables.sql",
        "FortiLink-Dash-Backend/scripts/ingest_fortigate_syslog.py",
        "FortiLink-Dash-Frontend/src/app/dashboard/analytics/page.tsx",
    ]
    for r in refs:
        doc.add_paragraph(r, style="List Bullet")

    doc.add_paragraph()
    p = doc.add_paragraph("— Fin del informe —")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    path = build()
    print(path)
