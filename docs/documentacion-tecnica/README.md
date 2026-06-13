# Documentación técnica — FortiLink Dash

Informe técnico del proyecto, organizado según la estructura académica del curso (tres partes).  
Los documentos viven en **GitHub** dentro de esta carpeta; es la práctica recomendada para que cualquier integrante o evaluador encuentre el “plano” del software junto al código.

| Parte | Archivo | Contenido |
|-------|---------|-----------|
| **I** | [01-descripcion-y-gestion.md](./01-descripcion-y-gestion.md) | Qué es el software, usuarios, ciclo de vida, control de cambios y despliegue |
| **II** | [02-entorno-servicios-e-infraestructura.md](./02-entorno-servicios-e-infraestructura.md) | Herramientas, servicios, librerías e infraestructura (entorno Unidad / AWS v3) |
| **III** | [03-arquitectura-e-integracion.md](./03-arquitectura-e-integracion.md) | Arquitectura lógica/física, bases de datos, red e integración entre componentes |

## Documentos relacionados (repositorio)

| Documento | Audiencia |
|-----------|-----------|
| [`INFORME_FINAL_FORTILINK_DASH_v2.md`](../INFORME_FINAL_FORTILINK_DASH_v2.md) | **Informe final consolidado** (entrega académica; supersede Word escritorio) |
| [`MANUAL_USUARIO_FORTILINK_DASH.md`](../../MANUAL_USUARIO_FORTILINK_DASH.md) | Operadores del panel |
| [`MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md`](../../MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md) | Desarrollo y base de datos |
| [`AWS_V3_OPERACION.md`](../../AWS_V3_OPERACION.md) | Runbook operación en nube |
| [`BITACORA.md`](../../BITACORA.md) | Historial de cambios técnicos |
| [`PROMPT_MAESTRO_FORTILINK_DASH_V1.md`](../../PROMPT_MAESTRO_FORTILINK_DASH_V1.md) | Estado operativo consolidado |
| [`EVALUACION3_AUTOMATION.md`](../EVALUACION3_AUTOMATION.md) | Ansible, pyATS, plan NETCONF (lan5) |
| [`COMPILACION_PROYECTO_FORTILINK_DASH.md`](../COMPILACION_PROYECTO_FORTILINK_DASH.md) | Inventario consolidado código y APIs |
| [`CISCO_AWS_FORTI_JUMP.md`](../CISCO_AWS_FORTI_JUMP.md) | Salto EC2→Forti→Cisco |
| [`NETWORK_SECURITY_ALERTS.md`](../NETWORK_SECURITY_ALERTS.md) | Alertas §9, reglas V2/V5, popup emergencia |
| [`automation/README.md`](../../automation/README.md) | Cómo ejecutar playbooks en campus |

## Entrega del informe

La versión para evaluación puede exportarse desde estos Markdown (PDF/Word) o entregarse como enlace al repositorio en la rama acordada (`lab-v2`).

**Última actualización:** 2026-06-11 (Sprint 7: alertas §9 + popup/sirena sincronizados; validado AWS)
