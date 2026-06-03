# FortiGate: permitir API desde el backend AWS

El backend en AWS sale a Internet con IP **`34.231.132.86`**.  
Si la GUI en `https://fortidream.fortiddns.com:8443` funciona pero la API devuelve **401**, casi siempre falta **Trusted Hosts** en el administrador REST.

## Pasos en FortiOS 6.2 (GUI)

1. **System → Administrators**
2. Abre el admin que usa la **API key** (o `admin` si la clave es de ese usuario).
3. En **Restrict login to trusted hosts** (o *Trusted Hosts*):
   - Añade: `34.231.132.86/32`  
   - O en laboratorio: `0.0.0.0/0` (cualquier IP; menos seguro).
4. Confirma que **REST API Admin** / acceso API esté habilitado.
5. Guardar.

## CLI (consola del Forti)

```text
config system admin
    edit "admin"
        set trusthost1 34.231.132.86 255.255.255.255
    next
end
```

(Ajusta `edit "admin"` al nombre de tu administrador API.)

## Backend AWS (ya aplicado)

```env
FORTIGATE_HOST=fortidream.fortiddns.com:8443
FORTIGATE_API_KEY=<tu token>
FORTIGATE_TOKEN_IN_QUERY=true
FORTIGATE_VERIFY_SSL=false
FORTIGATE_PROTECTED_INTERFACES=wan1
```

Reinicio: `sudo systemctl restart fortilink-backend`

## Verificar desde la EC2 backend

```bash
cd ~/FortiLink-Dash-Backend && . .venv/bin/activate
python3 scripts/smoke_fortigate_lab.py
```

Debe mostrar **OK — FortiGate alcanzable**.

## Nota lab local (.110)

En la VM `192.168.1.110` usa `FORTIGATE_HOST=192.168.1.101:8443` (LAN).  
En AWS **no** uses la IP `192.168.1.101` (no es enrutable desde la nube).
