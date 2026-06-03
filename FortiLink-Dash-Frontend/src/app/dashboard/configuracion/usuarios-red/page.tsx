"use client";

import { ChangeEvent, FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { RefreshCw, Search, Upload, UserPlus, Pencil, Trash2, Download } from "lucide-react";
import { RouteGuard } from "@/components/auth/route-guard";
import { apiFetch } from "@/lib/auth/api";
import { toast } from "@/hooks/use-toast";

type NetworkUser = {
  ID: number;
  Username: string;
  Password: string;
  Departamento: string | null;
  Cargo: string | null;
  isActive: boolean;
};

type UserPayload = {
  username: string;
  password: string;
  departamento: string;
  cargo: string;
  is_active: boolean;
};

const EMPTY_FORM: UserPayload = {
  username: "",
  password: "",
  departamento: "",
  cargo: "",
  is_active: true,
};

function UsuariosRedContent() {
  const [users, setUsers] = useState<NetworkUser[]>([]);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState("");
  const [createForm, setCreateForm] = useState<UserPayload>(EMPTY_FORM);
  const [editId, setEditId] = useState<number | null>(null);
  const [editForm, setEditForm] = useState<UserPayload>(EMPTY_FORM);
  const [selectedCsv, setSelectedCsv] = useState<File | null>(null);
  const [uploadingCsv, setUploadingCsv] = useState(false);

  const fetchUsers = useCallback(async (query = "") => {
    setLoading(true);
    try {
      const qs = query ? `?username=${encodeURIComponent(query)}` : "";
      const res = await apiFetch(`/api/users${qs}`, { cache: "no-store" });
      const body = (await res.json().catch(() => ({}))) as { users?: NetworkUser[]; error?: string };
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

  const onCreate = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/users", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(createForm),
      });
      const body = (await res.json().catch(() => ({}))) as { error?: string };
      if (!res.ok) {
        throw new Error(body.error || `HTTP ${res.status}`);
      }
      setCreateForm(EMPTY_FORM);
      toast({ title: "Usuario creado", description: "Se agregó correctamente a RDS." });
      await fetchUsers(search);
    } catch (err) {
      toast({
        title: "No se pudo crear usuario",
        description: String(err),
        variant: "destructive",
      });
    }
  };

  const onStartEdit = (u: NetworkUser) => {
    setEditId(u.ID);
    setEditForm({
      username: u.Username ?? "",
      password: u.Password ?? "",
      departamento: u.Departamento ?? "",
      cargo: u.Cargo ?? "",
      is_active: u.isActive !== false,
    });
  };

  const onToggleActive = async (u: NetworkUser) => {
    try {
      const res = await apiFetch(`/api/users/${u.ID}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_active: !u.isActive }),
      });
      const body = (await res.json().catch(() => ({}))) as { error?: string; detail?: string };
      if (!res.ok) {
        throw new Error(body.error || body.detail || `HTTP ${res.status}`);
      }
      toast({
        title: u.isActive ? "Usuario desactivado en RADIUS" : "Usuario activado en RADIUS",
        description: `${u.Username} — el portal cautivo ${u.isActive ? "ya no" : "vuelve a"} autenticar esta cuenta.`,
      });
      await fetchUsers(search);
    } catch (err) {
      toast({
        title: "No se pudo cambiar el estado",
        description: String(err),
        variant: "destructive",
      });
    }
  };

  const onSaveEdit = async () => {
    if (editId == null) return;
    try {
      const res = await apiFetch(`/api/users/${editId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(editForm),
      });
      const body = (await res.json().catch(() => ({}))) as { error?: string };
      if (!res.ok) {
        throw new Error(body.error || `HTTP ${res.status}`);
      }
      setEditId(null);
      toast({ title: "Usuario actualizado", description: "Cambios guardados correctamente." });
      await fetchUsers(search);
    } catch (err) {
      toast({
        title: "No se pudo actualizar",
        description: String(err),
        variant: "destructive",
      });
    }
  };

  const onDelete = async (id: number, username: string) => {
    const ok = window.confirm(`¿Eliminar usuario ${username}?`);
    if (!ok) return;
    try {
      const res = await apiFetch(`/api/users/${id}`, { method: "DELETE" });
      const body = (await res.json().catch(() => ({}))) as { error?: string };
      if (!res.ok) {
        throw new Error(body.error || `HTTP ${res.status}`);
      }
      toast({ title: "Usuario eliminado", description: `${username} fue eliminado.` });
      await fetchUsers(search);
    } catch (err) {
      toast({
        title: "No se pudo eliminar",
        description: String(err),
        variant: "destructive",
      });
    }
  };

  const onCsvFile = (e: ChangeEvent<HTMLInputElement>) => {
    setSelectedCsv(e.target.files?.[0] ?? null);
  };

  const onImportCsv = async () => {
    if (!selectedCsv) {
      toast({
        title: "CSV requerido",
        description: "Seleccione un archivo CSV antes de importar.",
        variant: "destructive",
      });
      return;
    }
    setUploadingCsv(true);
    try {
      const form = new FormData();
      form.append("file", selectedCsv);
      const res = await apiFetch("/api/users/import-csv", {
        method: "POST",
        body: form,
      });
      const body = (await res.json().catch(() => ({}))) as {
        ok?: boolean;
        inserted?: number;
        updated?: number;
        error?: string;
        details?: string[];
      };
      if (!res.ok) {
        const detailText = body.details?.join(" | ");
        throw new Error(body.error ? `${body.error}${detailText ? `: ${detailText}` : ""}` : `HTTP ${res.status}`);
      }
      toast({
        title: "Importación completada",
        description: `Insertados: ${body.inserted ?? 0}, actualizados: ${body.updated ?? 0}`,
      });
      setSelectedCsv(null);
      await fetchUsers(search);
    } catch (err) {
      toast({
        title: "Error al importar CSV",
        description: String(err),
        variant: "destructive",
      });
    } finally {
      setUploadingCsv(false);
    }
  };

  const onDownloadTemplate = () => {
    const url = "/formato_usuarios_red.xlt";
    const link = document.createElement("a");
    link.href = url;
    link.download = "formato_usuarios_red.xlt";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const helperCsv = useMemo(
    () =>
      "Plantilla .xlt o CSV: username,password,departamento,cargo. Opcional: is_active (1/0) para activar o desactivar en RADIUS.",
    []
  );

  return (
    <div className="min-h-screen bg-background p-4 md:p-8">
      <header className="mb-6 flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-2xl font-bold font-headline">Usuarios de red</h2>
          <p className="text-sm text-muted-foreground">
            Gestión de accesos para portal cautivo (tabla RDS <code>logs_seguridad.users</code>).
          </p>
        </div>
        <Button variant="outline" onClick={() => void fetchUsers(search)} disabled={loading}>
          <RefreshCw className={`mr-2 h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Actualizar
        </Button>
      </header>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <Card className="xl:col-span-1 border-border bg-card/60">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <UserPlus className="h-5 w-5 text-primary" />
              Crear usuario manual
            </CardTitle>
            <CardDescription>Alta uno a uno para acceso de red.</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-3" onSubmit={onCreate}>
              <Input
                placeholder="Username"
                value={createForm.username}
                onChange={(e) => setCreateForm((p) => ({ ...p, username: e.target.value }))}
                required
              />
              <Input
                placeholder="Password"
                type="password"
                value={createForm.password}
                onChange={(e) => setCreateForm((p) => ({ ...p, password: e.target.value }))}
                required
              />
              <Input
                placeholder="Departamento"
                value={createForm.departamento}
                onChange={(e) => setCreateForm((p) => ({ ...p, departamento: e.target.value }))}
              />
              <Input
                placeholder="Cargo"
                value={createForm.cargo}
                onChange={(e) => setCreateForm((p) => ({ ...p, cargo: e.target.value }))}
              />
              <label className="flex items-center gap-2 text-sm text-muted-foreground">
                <input
                  type="checkbox"
                  checked={createForm.is_active}
                  onChange={(e) => setCreateForm((p) => ({ ...p, is_active: e.target.checked }))}
                />
                Activo (puede autenticar en portal cautivo)
              </label>
              <Button type="submit" className="w-full">
                Crear usuario
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card className="xl:col-span-2 border-border bg-card/60">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Upload className="h-5 w-5 text-primary" />
              Importar usuarios por CSV
            </CardTitle>
            <CardDescription>{helperCsv}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Input type="file" accept=".csv,text/csv" onChange={onCsvFile} />
            <div className="flex flex-wrap gap-2">
              <Button onClick={onImportCsv} disabled={!selectedCsv || uploadingCsv}>
                {uploadingCsv ? "Importando..." : "Importar CSV"}
              </Button>
              <Button variant="outline" onClick={onDownloadTemplate}>
                <Download className="mr-2 h-4 w-4" />
                Descargar formato
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card className="mt-6 border-border bg-card/60">
        <CardHeader className="pb-3">
          <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
            <div>
              <CardTitle className="text-lg">Listado de usuarios</CardTitle>
              <CardDescription>Búsqueda por username y gestión completa (editar/eliminar).</CardDescription>
            </div>
            <div className="relative w-full md:w-80">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                className="pl-9"
                placeholder="Buscar por username..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") void fetchUsers(search);
                }}
              />
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {users.length === 0 ? (
            <p className="text-sm text-muted-foreground">No hay usuarios para mostrar.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="border-b border-border text-muted-foreground">
                  <tr>
                    <th className="px-3 py-2 text-left">ID</th>
                    <th className="px-3 py-2 text-left">Username</th>
                    <th className="px-3 py-2 text-left">Password</th>
                    <th className="px-3 py-2 text-left">Departamento</th>
                    <th className="px-3 py-2 text-left">Cargo</th>
                    <th className="px-3 py-2 text-left">Estado</th>
                    <th className="px-3 py-2 text-right">Acciones</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {users.map((u) => (
                    <tr key={u.ID} className="hover:bg-primary/5">
                      <td className="px-3 py-2">
                        <Badge variant="outline" className="font-mono">
                          {String(u.ID).padStart(4, "0")}
                        </Badge>
                      </td>
                      <td className="px-3 py-2">
                        {editId === u.ID ? (
                          <Input value={editForm.username} onChange={(e) => setEditForm((p) => ({ ...p, username: e.target.value }))} />
                        ) : (
                          u.Username
                        )}
                      </td>
                      <td className="px-3 py-2">
                        {editId === u.ID ? (
                          <Input
                            type="password"
                            value={editForm.password}
                            onChange={(e) => setEditForm((p) => ({ ...p, password: e.target.value }))}
                          />
                        ) : (
                          "********"
                        )}
                      </td>
                      <td className="px-3 py-2">
                        {editId === u.ID ? (
                          <Input
                            value={editForm.departamento}
                            onChange={(e) => setEditForm((p) => ({ ...p, departamento: e.target.value }))}
                          />
                        ) : (
                          u.Departamento || "—"
                        )}
                      </td>
                      <td className="px-3 py-2">
                        {editId === u.ID ? (
                          <Input value={editForm.cargo} onChange={(e) => setEditForm((p) => ({ ...p, cargo: e.target.value }))} />
                        ) : (
                          u.Cargo || "—"
                        )}
                      </td>
                      <td className="px-3 py-2">
                        {editId === u.ID ? (
                          <label className="flex items-center gap-2 text-xs">
                            <input
                              type="checkbox"
                              checked={editForm.is_active}
                              onChange={(e) =>
                                setEditForm((p) => ({ ...p, is_active: e.target.checked }))
                              }
                            />
                            Activo
                          </label>
                        ) : (
                          <button
                            type="button"
                            role="switch"
                            aria-checked={u.isActive}
                            title={
                              u.isActive
                                ? "Desactivar: no autentica en cautivo"
                                : "Activar en portal cautivo"
                            }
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
                        )}
                      </td>
                      <td className="px-3 py-2 text-right">
                        {editId === u.ID ? (
                          <div className="inline-flex gap-2">
                            <Button size="sm" onClick={onSaveEdit}>
                              Guardar
                            </Button>
                            <Button size="sm" variant="ghost" onClick={() => setEditId(null)}>
                              Cancelar
                            </Button>
                          </div>
                        ) : (
                          <div className="inline-flex gap-2">
                            <Button size="icon" variant="ghost" onClick={() => onStartEdit(u)}>
                              <Pencil className="h-4 w-4" />
                            </Button>
                            <Button size="icon" variant="ghost" onClick={() => void onDelete(u.ID, u.Username)}>
                              <Trash2 className="h-4 w-4 text-destructive" />
                            </Button>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default function UsuariosRedPage() {
  return (
    <RouteGuard permission="network_users:manage">
      <UsuariosRedContent />
    </RouteGuard>
  );
}
