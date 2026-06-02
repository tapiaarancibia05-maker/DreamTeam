"use client";

import { PERMISSION_CATALOG, permissionsForRole } from "@/lib/auth/permissions";
import type { DashboardRole } from "@/lib/auth/types";

type Props = {
  role: DashboardRole;
  permissions: string[];
  useRoleDefaults: boolean;
  onPermissionsChange?: (perms: string[]) => void;
  onUseRoleDefaultsChange?: (value: boolean) => void;
  disabled?: boolean;
  readOnly?: boolean;
  selectedUsername?: string;
};

export function PermissionEditor({
  role,
  permissions,
  useRoleDefaults,
  onPermissionsChange,
  onUseRoleDefaultsChange,
  disabled,
  readOnly,
  selectedUsername,
}: Props) {
  const effectiveChecked = readOnly
    ? permissions
    : useRoleDefaults
      ? permissionsForRole(role)
      : permissions;

  const toggle = (id: string) => {
    if (disabled || readOnly || useRoleDefaults || !onPermissionsChange) return;
    onPermissionsChange(
      permissions.includes(id) ? permissions.filter((p) => p !== id) : [...permissions, id],
    );
  };

  const applyRoleTemplate = () => {
    if (!onUseRoleDefaultsChange || !onPermissionsChange) return;
    onUseRoleDefaultsChange(true);
    onPermissionsChange(permissionsForRole(role));
  };

  return (
    <div className="space-y-2 rounded-lg border border-border/60 bg-muted/20 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-medium">
          Atribuciones del dashboard
          {readOnly && selectedUsername ? (
            <span className="ml-2 font-normal text-muted-foreground">— {selectedUsername}</span>
          ) : null}
        </p>
        {!readOnly && onUseRoleDefaultsChange ? (
          <button
            type="button"
            className="text-xs text-primary hover:underline disabled:opacity-50"
            disabled={disabled}
            onClick={applyRoleTemplate}
          >
            Usar permisos del rol
          </button>
        ) : null}
      </div>

      {!readOnly && onUseRoleDefaultsChange ? (
        <label className="flex items-center gap-2 text-xs text-muted-foreground">
          <input
            type="checkbox"
            checked={!useRoleDefaults}
            disabled={disabled}
            onChange={(e) => {
              const custom = e.target.checked;
              onUseRoleDefaultsChange(!custom);
              if (custom && onPermissionsChange) {
                onPermissionsChange(permissionsForRole(role));
              }
            }}
          />
          Personalizar permisos
        </label>
      ) : readOnly ? (
        <p className="text-xs text-muted-foreground">
          Rol: <span className="text-foreground">{role}</span>
          {useRoleDefaults ? " · permisos según rol" : " · permisos personalizados"}
        </p>
      ) : null}

      <div className="grid gap-2 sm:grid-cols-2">
        {PERMISSION_CATALOG.map((item) => (
          <label
            key={item.id}
            className={`flex items-start gap-2 rounded-md border px-2 py-1.5 text-xs ${
              readOnly
                ? effectiveChecked.includes(item.id)
                  ? "border-primary/30 bg-primary/5"
                  : "opacity-50"
                : useRoleDefaults
                  ? "opacity-60"
                  : ""
            }`}
          >
            <input
              type="checkbox"
              className="mt-0.5"
              checked={effectiveChecked.includes(item.id)}
              disabled={disabled || readOnly || useRoleDefaults}
              readOnly={readOnly}
              onChange={() => toggle(item.id)}
            />
            <span>{item.label}</span>
          </label>
        ))}
      </div>

      {!readOnly && useRoleDefaults && (
        <p className="text-[11px] text-muted-foreground">
          Se aplican los permisos predefinidos del rol «{role}».
        </p>
      )}
    </div>
  );
}
