"use client";

import type { ReactNode } from "react";
import type { TooltipProps } from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { CHART_TOOLTIP_BG, CHART_TOOLTIP_BORDER } from "./chart-theme";

export function formatBytes(n: number): string {
  if (!n || n < 1) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.min(Math.floor(Math.log(n) / Math.log(1024)), units.length - 1);
  return `${(n / 1024 ** i).toFixed(1)} ${units[i]}`;
}

export function ChartTooltip({
  active,
  payload,
  label,
  valueFormatter = (v) => String(v),
}: TooltipProps<number, string> & {
  valueFormatter?: (v: number) => string;
}) {
  if (!active || !payload?.length) return null;
  const row = payload[0];
  const pl = row.payload as { bucket_label?: string; bucket?: string; name?: string } | undefined;
  const displayLabel =
    label ?? pl?.bucket_label ?? pl?.bucket ?? (typeof pl?.name === "string" ? pl.name : undefined);
  return (
    <div
      className="rounded-lg border px-3 py-2 shadow-xl backdrop-blur-md"
      style={{
        backgroundColor: CHART_TOOLTIP_BG,
        borderColor: CHART_TOOLTIP_BORDER,
      }}
    >
      {displayLabel ? <p className="mb-1 text-xs text-muted-foreground">{displayLabel}</p> : null}
      <p className="text-sm font-semibold text-foreground">
        {row.name ? `${row.name}: ` : ""}
        {valueFormatter(Number(row.value))}
      </p>
      {payload.length > 1 ? (
        <ul className="mt-1 space-y-0.5 text-xs text-muted-foreground">
          {payload.slice(1).map((p) => (
            <li key={p.dataKey}>
              {p.name}: {valueFormatter(Number(p.value))}
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}

export function ChartCard({
  title,
  description,
  children,
  className,
  action,
}: {
  title: string;
  description: string;
  children: ReactNode;
  className?: string;
  action?: ReactNode;
}) {
  return (
    <Card
      className={`overflow-hidden border-border/60 bg-card/80 shadow-lg backdrop-blur-sm transition-shadow hover:shadow-xl ${className ?? ""}`}
    >
      <CardHeader className="flex flex-row items-start justify-between space-y-0 pb-2">
        <div className="space-y-1">
          <CardTitle className="text-base font-semibold tracking-tight">{title}</CardTitle>
          <CardDescription className="text-xs leading-relaxed">{description}</CardDescription>
        </div>
        {action}
      </CardHeader>
      <CardContent className="chart-enter pb-4">{children}</CardContent>
    </Card>
  );
}

export function ChartEmpty({ message }: { message: string }) {
  return (
    <div className="flex min-h-[220px] flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-border/60 bg-muted/10 px-4 py-10 text-center">
      <p className="text-sm text-muted-foreground">{message}</p>
    </div>
  );
}

export function GradientDefs({ id, color }: { id: string; color: string }) {
  return (
    <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={color} stopOpacity={0.45} />
      <stop offset="100%" stopColor={color} stopOpacity={0.02} />
    </linearGradient>
  );
}
