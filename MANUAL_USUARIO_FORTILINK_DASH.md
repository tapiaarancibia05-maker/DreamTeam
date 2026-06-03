# Manual de usuario — FortiLink Dash

**Versión:** 1.0  
**Fecha:** 2026-06-03  
**Audiencia:** administradores, supervisores y operadores del panel web  
**Proyecto:** FortiLink Dash — monitoreo FortiGate, analytics, SOC y gestión de usuarios

> Para desarrollo, base de datos y APIs: ver `MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md`.  
> Para despliegue AWS: ver `AWS_V3_OPERACION.md`.

---

## 1. ¿Qué es FortiLink Dash?

FortiLink Dash es un **panel web** para:

- Ver el estado de las **interfaces LAN** del FortiGate y los **clientes conectados**.
- Consultar **estadísticas de tráfico** (sitios, servicios, usuarios).
- Revisar **cumplimiento de seguridad (SOC)** y aplicar **bloqueos** de IP o URL en el firewall.
- Administrar **usuarios del panel** y **usuarios de la red** (portal cautivo).

No sustituye la consola FortiGate; la complementa con una vista unificada y tareas habituales del laboratorio.

---

## 2. Acceso al sistema

### 2.1 Requisitos

- Navegador actualizado (Chrome, Edge o Firefox).
- Conexión a Internet.
- Usuario y contraseña **del panel** (no confundir con la clave del portal Wi‑Fi).

### 2.2 URL del panel (entorno activo AWS v3)

| Servicio | Dirección |
|----------|-----------|
| **Panel web** | http://32.192.129.186:3000 |
| Página de inicio de sesión | http://32.192.129.186:3000/login |

Si el enlace no carga, el equipo de infraestructura debe verificar que las máquinas AWS estén **encendidas** (ver §8).

### 2.3 Iniciar sesión

1. Abra la URL de login.
2. Ingrese **usuario** y **contraseña** entregados por el administrador del proyecto.
3. Pulse **Iniciar sesión**.
4. Tras un login correcto, el sistema lo llevará a la primera pantalla permitida según su rol (normalmente **Analytics** o **FortiGate**).

**Cerrar sesión:** botón **Salir** en la barra lateral inferior.

### 2.4 Si aparece “Cargando sesión…” sin avanzar

- Espere unos 20 segundos y recargue la página (F5).
- Si persiste, el backend AWS puede estar apagado o inalcanzable; contacte al administrador (§8).

---

## 3. Roles y permisos

Cada cuenta tiene un **rol**. El menú solo muestra las secciones que puede usar.

| Rol | Descripción general |
|-----|---------------------|
| **Administrador** | Acceso completo: FortiGate, Analytics, SOC, usuarios del panel y usuarios de red. |
| **Supervisor** | FortiGate, Analytics, SOC y usuarios de red; no gestiona cuentas del panel. |
| **Usuario** | Solo lectura del panel **FortiGate** (interfaces y clientes). |

El administrador puede asignar **permisos personalizados** por usuario (lista de casillas en la ficha del usuario).

### 3.1 Resumen de permisos

| Permiso | Qué permite |
|---------|-------------|
| Ver panel FortiGate | Ver interfaces y tabla de clientes LAN |
| Modificar interfaces | Activar o desactivar puertos desde el panel |
| Ver Analytics | Gráficos de tráfico y ranking de sitios |
| Ver SOC | Pantalla de cumplimiento y listas de bloqueo |
| Acciones SOC | Bloquear y desbloquear IP o URL |
| Gestionar usuarios de red | Alta, edición, CSV para portal cautivo |
| Gestionar usuarios del dashboard | Crear cuentas del panel y permisos |

---

## 4. Navegación

Al entrar verá una **barra lateral** (puede contraerla con el botón **Menú**).

| Entrada del menú | Ruta | Quién la ve |
|------------------|------|-------------|
| **FortiGate** | Panel principal de interfaces | Casi todos |
| **Analytics** | Gráficos de tráfico | Admin y supervisor (con permiso) |
| **SOC** → Cumplimiento | Barras de baseline | Admin y supervisor |
| **SOC** → Bloqueos | IP y URL bloqueadas | Admin y supervisor |
| **Configuración** → Usuarios Dashboard | Cuentas del panel | Solo administrador |
| **Configuración** → Usuarios de red | Cuentas portal cautivo | Admin y supervisor |

En la parte inferior de la barra aparece su **nombre**, **rol** y el botón **Salir**.

---

## 5. FortiGate (panel principal)

**Ruta:** menú **FortiGate** o `/dashboard`

### 5.1 Qué muestra

- **Estado del equipo:** indicador Online/Offline según comunicación con el FortiGate.
- **Tabla de interfaces:** nombre, estado, IP, tipo, velocidad, cantidad de clientes.
- **Detalle de clientes LAN:** dispositivos detectados por interfaz (nombre, MAC, IP, sistema operativo si está disponible).

Ejemplo: un switch Cisco en el puerto **lan5** puede aparecer como cliente `Switch` con versión IOS en la columna de sistema operativo.

### 5.2 Buscar

Use el cuadro **Buscar interfaz o IP…** para filtrar filas.

### 5.3 Acciones (si tiene permiso)

En la columna **Acción** puede **activar o desactivar** una interfaz física (no use esto en **wan1** si el administrador la marcó como protegida).

Solo personal autorizado debe cambiar el estado de puertos.

### 5.4 Configuración activa (administrador)

Si tiene permiso de configuración, verá secciones adicionales con parámetros leídos del FortiGate. No modifique valores sin coordinación con el equipo de red.

---

## 6. Analytics

**Ruta:** menú **Analytics** o `/dashboard/analytics`

### 6.1 Para qué sirve

Muestra tráfico registrado desde los logs del FortiGate (últimos 1, 7 o 30 días):

- Resumen: sesiones, bytes, usuarios y destinos únicos.
- Gráfico de **servicios** más usados.
- **Destinos** más visitados.
- **Banda ancha** en el tiempo.
- **Usuarios** con más sitios distintos.
- **Ranking de sitios por usuario** (tarjetas con porcentajes).

### 6.2 Uso recomendado

1. Elija el rango de días en el selector superior.
2. Espere a que carguen los gráficos (requiere datos en la base de datos).
3. Si todo está en cero, puede que aún no haya ingesta de logs o el syslog esté detenido; avise al administrador.

Los datos dependen de que el FortiGate envíe syslog al servidor configurado y de la ingesta automática cada minuto.

---

## 7. SOC (seguridad operativa)

### 7.1 Cumplimiento

**Ruta:** **SOC** → Cumplimiento o `/dashboard/soc/compliance`

Muestra el **porcentaje de cumplimiento** del baseline de seguridad del FortiGate (políticas, logging, RADIUS, syslog, etc.).

- Barras verdes/ámbar/rojas según el umbral.
- Solo lectura para quien tiene permiso **Ver SOC**.

Sirve para auditorías y para ver qué falta corregir en el firewall.

### 7.2 Bloqueos

**Ruta:** **SOC** → Bloqueos o `/dashboard/soc/blocks`

Pestañas **IP** y **URL**:

| Acción | Descripción |
|--------|-------------|
| Ver lista | IPs o dominios ya bloqueados en el FortiGate |
| Bloquear | Agregar una IP o URL maliciosa o de prueba |
| Desbloquear | Quitar un elemento de la lista |

Requiere permiso **Acciones SOC**. Los bloqueos se aplican en el FortiGate en el grupo de listas configurado por el proyecto (`SOC_BLOCKLIST`).

**Precaución:** no bloquee IPs de infraestructura (gateway, RADIUS, panel AWS) sin autorización.

---

## 8. Configuración

### 8.1 Usuarios de red (portal cautivo)

**Ruta:** **Configuración** → **Usuarios de red**

Gestiona quién puede autenticarse en el **portal cautivo** del FortiGate (Wi‑Fi / LAN del laboratorio).

| Función | Cómo |
|---------|------|
| Alta manual | Formulario con usuario, contraseña, departamento, cargo |
| Buscar | Campo de búsqueda por nombre de usuario |
| Editar | Icono de lápiz en la fila |
| Eliminar | Botón eliminar (confirmar) |
| Carga masiva | **Importar CSV** con el formato oficial |
| Plantilla | **Descargar formato** (`formato_usuarios_red.xlt`) |

La contraseña en pantalla se muestra enmascarada (`********`); al editar puede cambiarla.

**Importante:** estos usuarios **no** son los del login del panel FortiLink. Son los que usan el navegador cuando el FortiGate pide usuario y clave en la red del laboratorio (formato típico: `nombre@duocuc`).

### 8.2 Usuarios del dashboard (solo administrador)

**Ruta:** **Configuración** → **Usuarios Dashboard**

| Función | Descripción |
|---------|-------------|
| Crear usuario | Cuenta nueva para entrar a FortiLink Dash |
| Rol | Administrador, supervisor o usuario |
| Permisos | Clic en el nombre → marcar permisos personalizados |
| Activo | Usuario inactivo no puede iniciar sesión |

No desactive al último administrador sin crear otro antes.

---

## 9. Portal cautivo (usuarios finales de la red)

Esta sección es para **quien se conecta al Wi‑Fi/LAN**, no para operar el panel.

1. Conecte el cable o Wi‑Fi a una interfaz del FortiGate (`lan`, `lan2`, … `lan5`).
2. Abra el navegador; aparecerá el **portal cautivo** del FortiGate.
3. Ingrese usuario y contraseña de **usuarios de red** (los que gestiona el administrador en §8.1).
4. Tras autenticación correcta, tendrá acceso a Internet según las políticas del firewall.

Si no aparece el portal, avise al administrador (políticas cautivas o RADIUS).

---

## 10. Problemas frecuentes

| Síntoma | Posible causa | Qué hacer |
|---------|---------------|-----------|
| No carga la página del panel | Frontend AWS apagado | Avisar administrador; ver `AWS_V3_OPERACION.md` |
| Login falla “credenciales inválidas” | Usuario inactivo o clave incorrecta | Verificar con administrador |
| “Cargando sesión…” infinito | Backend caído o timeout de red | Recargar; revisar estado AWS |
| FortiGate “Offline” | FortiGate sin API o trusthost | Administrador revisa Forti y red |
| Analytics vacío | Sin syslog o ingesta detenida | Administrador revisa servidor syslog |
| SOC no bloquea | Sin permiso `soc:action` o baseline incompleto | Pedir permiso o corregir baseline |
| No ve menú SOC/Analytics | Rol o permisos limitados | Administrador ajusta permisos |

---

## 11. Glosario breve

| Término | Significado |
|---------|-------------|
| FortiGate | Firewall del laboratorio (Forti_Dream) |
| Portal cautivo | Página de login de la red antes de navegar |
| RADIUS | Servicio que valida usuario/clave del cautivo |
| Syslog | Envío de logs del Forti hacia el servidor de análisis |
| SOC | Módulo de cumplimiento y bloqueos en el panel |
| LAN / lan5 | Segmentos de red físicos del Forti; lan5 = red del switch Cisco |

---

## 12. Contacto y soporte interno

Para el curso **SDN / FortiLink Dash**:

1. Consulte primero a quien administra las cuentas AWS y el FortiGate.
2. Documentación técnica del equipo: `BITACORA.md`, `PENDIENTES.md`.
3. No comparta contraseñas del panel ni de usuarios de red por canales públicos.

---

*Manual de usuario v1.0 — FortiLink Dash. Actualizar junto con `MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md` cuando cambien rutas, roles o URLs de producción.*
