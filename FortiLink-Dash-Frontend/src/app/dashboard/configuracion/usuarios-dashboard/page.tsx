"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { RefreshCw, Search, UserPlus, Pencil, Trash2 } from "lucide-react";
import { RouteGuard } from "@/components/auth/route-guard";
import { PermissionEditor } from "@/components/auth/permission-editor";
import { apiFetch } from "@/lib/auth/api";
import { ROLE_LABELS, permissionsForRole } from "@/lib/auth/permissions";
import type { DashboardRole } from "@/lib/auth/types";
import { toast } from "@/hooks/use-toast";

type DashboardUserRow = {
  id: number;
  username: string;
  fullName: string;
  email: string;
  role: DashboardRole;
  isActive: boolean;
  permissions: string[];
  useCustomPermissions: boolean;
  createdAt?: string;
  lastLoginAt?: string | null;
};

type UserForm = {
  username: string;
  password: string;
  full_name: string;
  email: string;
  role: DashboardRole;
  is_active: boolean;
  permissions: string[];
  use_role_defaults: boolean;
};

const EMPTY_FORM: UserForm = {
  username: "",
  password: "",
  full_name: "",
  email: "",
  role: "usuario",
  is_active: true,
  permissions: permissionsForRole("usuario"),
  use_role_defaults: true,
};

const ROLES: DashboardRole[] = ["administrador", "supervisor", "usuario"];

function userToForm(u: DashboardUserRow): UserForm {
  return {
    username: u.username,
    password: "",
    full_name: u.fullName,
    email: u.email,
    role: u.role,
    is_active: u.isActive,
    permissions: u.permissions?.length ? u.permissions : permissionsForRole(u.role),
    use_role_defaults: !u.useCustomPermissions,
  };
}

function buildPayload(form: UserForm, includePassword: boolean): Record<string, unknown> {
  const payload: Record<string, unknown> = {
    username: form.username,
    full_name: form.full_name,
    email: form.email,
    role: form.role,
    is_active: form.is_active,
    use_role_defaults: form.use_role_defaults,
  };
  if (includePassword && form.password.trim()) {
    payload.password = form.password;
  }
  if (!form.use_role_defaults) {
    payload.permissions = form.permissions;
  }
  return payload;
}

function UsuariosDashboardContent() {
  const [users, setUsers] = useState<DashboardUserRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState("");
  const [createForm, setCreateForm] = useState<UserForm>(EMPTY_FORM);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState<UserForm>(EMPTY_FORM);

  const selectedUser = users.find((u) => u.id === selectedId) ?? null;

  const fetchUsers = useCallback(async (query = "") => {
    setLoading(true);
    try {
      const qs = query ? `?username=${encodeURIComponent(query)}` : "";
      const res = await apiFetch(`/api/dashboard-users${qs}`, { cache: "no-store" });
      const body = (await res.json().catch(() => ({}))) as { users?: DashboardUserRow[]; error?: string };
      if (!res.ok) {
        throw new Error(body.error || `HTTP ${res.status}`);
      }
      setUsers(body.users ?? []);
    } catch (err) {
      toast({
        title: "Error al cargar usuarios",
        description: String(err),
        variant: "destructive",
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchUsers();
  }, [fetchUsers]);

  useEffect(() => {
    if (selectedId == null) return;
    const stillExists = users.some((u) => u.id === selectedId);
    if (!stillExists) {
      setSelectedId(null);
      setEditing(false);
    }
  }, [users, selectedId]);

  const onSelectUser = (u: DashboardUserRow) => {
    setSelectedId(u.id);
    setEditing(false);
    setEditForm(userToForm(u));
  };

  const onStartEdit = (u: DashboardUserRow) => {
    setSelectedId(u.id);
    setEditing(true);
    setEditForm(userToForm(u));
  };

  const onRoleChange = (role: DashboardRole, useDefaults: boolean) => {
    setEditForm((f) => ({
      ...f,
      role,
      permissions: useDefaults ? permissionsForRole(role) : f.permissions,
    }));
  };

  const onCreate = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/dashboard-users", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(buildPayload(createForm, true)),
      });
      const body = (await res.json().catch(() => ({}))) as {
        user?: DashboardUserRow;
        error?: string;
        detail?: string;
      };
      if (!res.ok) {
        throw new Error(body.error || body.detail || `HTTP ${res.status}`);
      }
      setCreateForm(EMPTY_FORM);
      toast({ title: "Usuario creado", description: "Cuenta de dashboard registrada." });
      await fetchUsers(search);
      if (body.user) {
        onSelectUser(body.user);
      }
    } catch (err) {
      toast({
        title: "No se pudo crear",
        description: String(err),
        variant: "destructive",
      });
    }
  };

  const onSaveEdit = async () => {
    if (selectedId == null) return;
    try {
      const res = await apiFetch(`/api/dashboard-users/${selectedId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(buildPayload(editForm, false)),
      });
      const body = (await res.json().catch(() => ({}))) as {
        user?: DashboardUserRow;
        error?: string;
        detail?: string;
      };
      if (!res.ok) {
        throw new Error(body.error || body.detail || `HTTP ${res.status}`);
      }
      setEditing(false);
      toast({ title: "Usuario actualizado" });
      await fetchUsers(search);
      if (body.user) {
        setEditForm(userToForm(body.user));
      }
    } catch (err) {
      toast({
        title: "No se pudo actualizar",
        description: String(err),
        variant: "destructive",
      });
    }
  };

  const onToggleActive = async (u: DashboardUserRow) => {
    try {
      const res = await apiFetch(`/api/dashboard-users/${u.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_active: !u.isActive }),
      });
      const body = (await res.json().catch(() => ({}))) as {
        user?: DashboardUserRow;
        error?: string;
        detail?: string;
      };
      if (!res.ok) {
        throw new Error(body.error || body.detail || `HTTP ${res.status}`);
      }
      toast({
        title: u.isActive ? "Usuario desactivado" : "Usuario activado",
        description: u.username,
      });
      await fetchUsers(search);
      if (body.user && selectedId === u.id) {
        setEditForm(userToForm(body.user));
      }
    } catch (err) {
      toast({
        title: "No se pudo cambiar el estado",
        description: String(err),
        variant: "destructive",
      });
    }
  };

  const onDelete = async (id: number) => {
    if (!confirm("¿Eliminar este usuario del dashboard?")) return;
    try {
      const res = await apiFetch(`/api/dashboard-users/${id}`, { method: "DELETE" });
      const body = (await res.json().catch(() => ({}))) as { error?: string };
      if (!res.ok) {
        throw new Error(body.error || `HTTP ${res.status}`);
      }
      if (selectedId === id) {
        setSelectedId(null);
        setEditing(false);
      }
      toast({ title: "Usuario eliminado" });
      await fetchUsers(search);
    } catch (err) {
      toast({
        title: "No se pudo eliminar",
        description: String(err),
        variant: "destructive",
      });
    }
  };

  return (
    <div className="p-6 space-y-6 max-w-6xl">
      <div>
        <h1 className="text-2xl font-bold font-headline">Usuarios de Dashboard</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Cree, modifique o elimine cuentas del panel. Haga clic en un nombre de usuario para ver sus atribuciones.
          Los usuarios de red (portal cautivo) se gestionan en <strong>Usuarios de red</strong>.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Nuevo usuario</CardTitle>
          <CardDescription>Los permisos iniciales siguen el rol seleccionado.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={(e) => void onCreate(e)} className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            <Input
              placeholder="Usuario *"
              value={createForm.username}
              onChange={(e) => setCreateForm((f) => ({ ...f, username: e.target.value }))}
              required
              minLength={3}
            />
            <Input
              type="password"
              placeholder="Contrasena * (min. 6)"
              value={createForm.password}
              onChange={(e) => setCreateForm((f) => ({ ...f, password: e.target.value }))}
              required
              minLength={6}
            />
            <select
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              value={createForm.role}
              onChange={(e) => {
                const role = e.target.value as DashboardRole;
                setCreateForm((f) => ({
                  ...f,
                  role,
                  permissions: permissionsForRole(role),
                }));
              }}
            >
              {ROLES.map((r) => (
                <option key={r} value={r}>
                  {ROLE_LABELS[r]}
                </option>
              ))}
            </select>
            <Input
              placeholder="Nombre completo"
              value={createForm.full_name}
              onChange={(e) => setCreateForm((f) => ({ ...f, full_name: e.target.value }))}
            />
            <Input
              type="email"
              placeholder="Correo"
              value={createForm.email}
              onChange={(e) => setCreateForm((f) => ({ ...f, email: e.target.value }))}
            />
            <Button type="submit" className="self-end">
              <UserPlus className="h-4 w-4 mr-2" />
              Crear usuario
            </Button>
          </form>
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-5">
        <Card className="lg:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-lg">Listado</CardTitle>
              <CardDescription>{users.length} usuario(s) registrados</CardDescription>
            </div>
            <div className="flex gap-2">
              <div className="relative">
                <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
                <Input
                  className="pl-8 w-48"
                  placeholder="Buscar…"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && void fetchUsers(search)}
                />
              </div>
              <Button variant="outline" size="icon" onClick={() => void fetchUsers(search)} disabled={loading}>
                <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              </Button>
            </div>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-muted-foreground border-b">
                <tr>
                  <th className="text-left py-2 px-2">Usuario</th>
                  <th className="text-left py-2 px-2">Nombre</th>
                  <th className="text-left py-2 px-2">Rol</th>
                  <th className="text-left py-2 px-2">Estado</th>
                  <th className="text-right py-2 px-2">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {users.map((u) => (
                  <tr
                    key={u.id}
                    className={selectedId === u.id ? "bg-primary/5" : undefined}
                  >
                    <td className="py-2 px-2">
                      <button
                        type="button"
                        className="font-medium text-left hover:text-primary hover:underline"
                        onClick={() => onSelectUser(u)}
                      >
                        {u.username}
                      </button>
                    </td>
                    <td className="py-2 px-2 text-muted-foreground">{u.fullName || "—"}</td>
                    <td className="py-2 px-2">
                      <Badge variant="outline">{ROLE_LABELS[u.role]}</Badge>
                    </td>
                    <td className="py-2 px-2">
                      <button
                        type="button"
                        role="switch"
                        aria-checked={u.isActive}
                        title={u.isActive ? "Clic para desactivar" : "Clic para activar"}
                        onClick={() => void onToggleActive(u)}
                        className={`inline-flex items-center gap-2 rounded-full border px-2.5 py-1 text-xs font-medium transition-colors ${
                          u.isActive
                            ? "border-primary/40 bg-primary/15 text-primary hover:bg-primary/25"
                            : "border-border bg-muted text-muted-foreground hover:bg-muted/80"
                        }`}
                      >
                        <span
                          className={`h-2 w-2 rounded-full ${u.isActive ? "bg-primary" : "bg-muted-foreground/50"}`}
                        />
                        {u.isActive ? "Activo" : "Inactivo"}
                      </button>
                    </td>
                    <td className="py-2 px-2 text-right space-x-1">
                      <Button variant="ghost" size="icon" onClick={() => onStartEdit(u)}>
                        <Pencil className="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="text-destructive"
                        onClick={() => void onDelete(u.id)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-lg">Atribuciones</CardTitle>
            <CardDescription>
              {selectedUser
                ? editing
                  ? "Modifique los permisos y guarde los cambios."
                  : "Permisos activos del usuario seleccionado."
                : "Seleccione un usuario del listado."}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {!selectedUser ? (
              <p className="text-sm text-muted-foreground">
                Haga clic en el nombre de un usuario para ver qué puede hacer en el dashboard.
              </p>
            ) : editing ? (
              <>
                <div className="grid gap-2">
                  <Input
                    value={editForm.username}
                    onChange={(e) => setEditForm((f) => ({ ...f, username: e.target.value }))}
                    placeholder="Usuario"
                  />
                  <Input
                    type="password"
                    placeholder="Nueva contrasena (opcional)"
                    value={editForm.password}
                    onChange={(e) => setEditForm((f) => ({ ...f, password: e.target.value }))}
                  />
                  <select
                    className="flex h-10 rounded-md border border-input bg-background px-2 text-sm"
                    value={editForm.role}
                    onChange={(e) =>
                      onRoleChange(e.target.value as DashboardRole, editForm.use_role_defaults)
                    }
                  >
                    {ROLES.map((r) => (
                      <option key={r} value={r}>
                        {ROLE_LABELS[r]}
                      </option>
                    ))}
                  </select>
                  <label className="flex items-center gap-2 text-xs">
                    <input
                      type="checkbox"
                      checked={editForm.is_active}
                      onChange={(e) => setEditForm((f) => ({ ...f, is_active: e.target.checked }))}
                    />
                    Activo
                  </label>
                </div>
                <PermissionEditor
                  role={editForm.role}
                  permissions={editForm.permissions}
                  useRoleDefaults={editForm.use_role_defaults}
                  onPermissionsChange={(permissions) => setEditForm((f) => ({ ...f, permissions }))}
                  onUseRoleDefaultsChange={(use_role_defaults) =>
                    setEditForm((f) => ({
                      ...f,
                      use_role_defaults,
                      permissions: use_role_defaults ? permissionsForRole(f.role) : f.permissions,
                    }))
                  }
                />
                <div className="flex gap-2">
                  <Button size="sm" onClick={() => void onSaveEdit()}>
                    Guardar
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => {
                      setEditing(false);
                      if (selectedUser) setEditForm(userToForm(selectedUser));
                    }}
                  >
                    Cancelar
                  </Button>
                </div>
              </>
            ) : (
              <PermissionEditor
                readOnly
                selectedUsername={selectedUser.username}
                role={selectedUser.role}
                permissions={selectedUser.permissions}
                useRoleDefaults={!selectedUser.useCustomPermissions}
              />
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default function UsuariosDashboardPage() {
  return (
    <RouteGuard permission="dashboard_users:manage">
      <UsuariosDashboardContent />
    </RouteGuard>
  );
}
