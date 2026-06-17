"use client";

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  Treemap,
  XAxis,
  YAxis,
} from "recharts";
import { Skeleton } from "@/components/ui/skeleton";
import {
  CHART_AXIS,
  CHART_COLORS,
  CHART_GRID,
  colorAt,
} from "./chart-theme";
import {
  ChartCard,
  ChartEmpty,
  ChartTooltip,
  formatBytes,
  GradientDefs,
} from "./chart-primitives";
import { CHART_TOOLTIP_BG, CHART_TOOLTIP_BORDER } from "./chart-theme";

export type ChartRow = { label: string; name: string; value: number };

type BandwidthRow = { bucket: string; bucket_label?: string; total_bytes: number };

export function ServicesDonutChart({
  data,
  loading,
}: {
  data: ChartRow[];
  loading: boolean;
}) {
  const total = data.reduce((s, d) => s + d.value, 0);

  return (
    <ChartCard title="Servicios más utilizados" description="Distribución de tráfico por servicio">
      {loading ? (
        <Skeleton className="h-[300px] rounded-xl" />
      ) : data.length === 0 ? (
        <ChartEmpty message="Sin servicios en el período." />
      ) : (
        <div className="relative h-[300px]">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius={72}
                outerRadius={108}
                paddingAngle={3}
                animationDuration={800}
                animationBegin={0}
              >
                {data.map((_, i) => (
                  <Cell key={i} fill={colorAt(i)} stroke="hsl(205, 14%, 10%)" strokeWidth={2} />
                ))}
              </Pie>
              <Tooltip content={<ChartTooltip valueFormatter={formatBytes} />} />
            </PieChart>
          </ResponsiveContainer>
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-xs uppercase tracking-wider text-muted-foreground">Total</span>
            <span className="text-lg font-bold tabular-nums">{formatBytes(total)}</span>
          </div>
        </div>
      )}
    </ChartCard>
  );
}

export function DomainsBarChart({
  data,
  loading,
}: {
  data: ChartRow[];
  loading: boolean;
}) {
  return (
    <ChartCard
      title="Destinos más visitados"
      description="Top dominios e IPs por número de visitas"
    >
      {loading ? (
        <Skeleton className="h-[300px] rounded-xl" />
      ) : data.length === 0 ? (
        <ChartEmpty message="Sin destinos en el período." />
      ) : (
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={data} layout="vertical" margin={{ left: 4, right: 20, top: 8, bottom: 8 }}>
            <CartesianGrid strokeDasharray="4 4" stroke={CHART_GRID} horizontal={false} />
            <XAxis type="number" tick={{ fill: CHART_AXIS, fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis
              type="category"
              dataKey="name"
              width={130}
              tick={{ fill: CHART_AXIS, fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip content={<ChartTooltip />} cursor={{ fill: "hsl(221, 94%, 54%, 0.08)" }} />
            <Bar dataKey="value" radius={[0, 8, 8, 0]} maxBarSize={22} animationDuration={700}>
              {data.map((_, i) => (
                <Cell key={i} fill={colorAt(i)} fillOpacity={0.9} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  );
}

export function BandwidthAreaChart({
  data,
  days,
  loading,
}: {
  data: BandwidthRow[];
  days: number;
  loading: boolean;
}) {
  const accent = CHART_COLORS[2];

  return (
    <ChartCard
      title="Banda ancha en el tiempo"
      description={
        days === 1
          ? "Tráfico agregado por hora (UTC)"
          : "Tráfico agregado por día"
      }
      className="lg:col-span-2"
    >
      {loading ? (
        <Skeleton className="h-[320px] rounded-xl" />
      ) : data.length === 0 ? (
        <ChartEmpty message="Sin datos de banda ancha en el período." />
      ) : (
        <ResponsiveContainer width="100%" height={320}>
          <AreaChart data={data} margin={{ bottom: days === 1 ? 48 : 24, left: 8, right: 16, top: 12 }}>
            <defs>
              <GradientDefs id="bw-fill" color={accent} />
            </defs>
            <CartesianGrid strokeDasharray="4 4" stroke={CHART_GRID} vertical={false} />
            <XAxis
              dataKey="bucket_label"
              tick={{ fill: CHART_AXIS, fontSize: 10 }}
              interval={days === 1 ? 2 : 0}
              angle={days === 1 ? -32 : 0}
              textAnchor={days === 1 ? "end" : "middle"}
              height={days === 1 ? 56 : 32}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              tickFormatter={(v) => formatBytes(Number(v))}
              width={76}
              tick={{ fill: CHART_AXIS, fontSize: 11 }}
              domain={[0, (max: number) => Math.max(max * 1.12, 1)]}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              content={
                <ChartTooltip
                  valueFormatter={formatBytes}
                />
              }
            />
            <Area
              type="monotone"
              dataKey="total_bytes"
              name="Tráfico"
              stroke={accent}
              strokeWidth={2.5}
              fill="url(#bw-fill)"
              dot={days === 1 ? { r: 3, fill: accent, strokeWidth: 0 } : false}
              activeDot={{ r: 6, fill: accent, stroke: "#fff", strokeWidth: 2 }}
              animationDuration={900}
            />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  );
}

export type TreemapUserNode = {
  name: string;
  size: number;
  sites: number;
  visits: number;
  topSite?: string;
};

function treemapDisplayName(name: string | undefined): string {
  if (!name || name === "sin_usuario") return "Sin usuario";
  const at = name.indexOf("@");
  if (at > 0) return name.slice(0, at);
  return name.length > 18 ? `${name.slice(0, 16)}…` : name;
}

function treemapSiteLabel(site: string | undefined, maxLen = 24): string {
  if (!site) return "—";
  const trimmed = site.trim();
  if (trimmed.length <= maxLen) return trimmed;
  return `${trimmed.slice(0, maxLen - 1)}…`;
}

export function UsersTreemapChart({
  data,
  loading,
}: {
  data: TreemapUserNode[];
  loading: boolean;
}) {
  return (
    <ChartCard
      title="Usuarios con más sitios"
      description="Tamaño = sitios distintos visitados. La etiqueta muestra el destino más frecuente."
      className="lg:col-span-2"
    >
      {loading ? (
        <Skeleton className="h-[320px] rounded-xl" />
      ) : data.length === 0 ? (
        <ChartEmpty message="Sin usuarios en el período." />
      ) : (
        <ResponsiveContainer width="100%" height={320}>
          <Treemap
            data={data}
            dataKey="size"
            nameKey="name"
            stroke="hsl(205, 14%, 10%)"
            animationDuration={600}
            content={<ModernTreemapContent />}
          >
            <Tooltip content={<TreemapUserTooltip />} cursor={{ fill: "rgba(255,255,255,0.06)" }} />
          </Treemap>
        </ResponsiveContainer>
      )}
    </ChartCard>
  );
}

function TreemapUserTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ payload?: TreemapUserNode }>;
}) {
  if (!active || !payload?.length) return null;
  const node = payload[0]?.payload;
  if (!node) return null;
  const display = treemapDisplayName(node.name);
  const fullName = node.name === "sin_usuario" ? "Sin usuario" : node.name;

  return (
    <div
      className="rounded-lg border px-3 py-2.5 shadow-xl backdrop-blur-md"
      style={{
        backgroundColor: CHART_TOOLTIP_BG,
        borderColor: CHART_TOOLTIP_BORDER,
      }}
    >
      <p className="text-sm font-semibold text-foreground">{display}</p>
      {fullName !== display ? (
        <p className="text-xs text-muted-foreground">{fullName}</p>
      ) : null}
      {node.topSite ? (
        <p className="mt-2 text-sm text-foreground">
          <span className="text-muted-foreground">Más visitado: </span>
          <strong className="break-all">{node.topSite}</strong>
        </p>
      ) : null}
      <p className="mt-1 text-sm tabular-nums text-foreground">
        <span className="text-muted-foreground">Sitios distintos: </span>
        <strong>{Number(node.sites).toLocaleString()}</strong>
      </p>
      <p className="text-xs tabular-nums text-muted-foreground">
        {Number(node.visits).toLocaleString()} sesiones en el período
      </p>
    </div>
  );
}

function ModernTreemapContent(props: {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  name?: string;
  index?: number;
  sites?: number;
  visits?: number;
  size?: number;
  topSite?: string;
}) {
  const { x = 0, y = 0, width = 0, height = 0, name, index = 0, topSite } = props;
  if (width < 36 || height < 28) return null;

  const fill = colorAt(index);
  const display = treemapDisplayName(name);
  const siteLabel = treemapSiteLabel(topSite, Math.max(10, Math.floor(width / 7)));
  const fontSize = Math.min(15, Math.max(11, Math.floor(width / 9)));
  const showTopSite = height >= 52 && width >= 72 && Boolean(siteLabel);
  const centerY = showTopSite ? y + height / 2 - 6 : y + height / 2;

  return (
    <g>
      <rect
        x={x + 2}
        y={y + 2}
        width={width - 4}
        height={height - 4}
        fill={fill}
        fillOpacity={0.92}
        rx={8}
        className="transition-opacity hover:opacity-90"
      />
      <text
        x={x + width / 2}
        y={centerY}
        textAnchor="middle"
        dominantBaseline="middle"
        fill="#ffffff"
        fontSize={fontSize}
        fontWeight={700}
        stroke="rgba(15, 23, 42, 0.75)"
        strokeWidth={3}
        paintOrder="stroke fill"
        style={{ pointerEvents: "none" }}
      >
        {display}
      </text>
      {showTopSite ? (
        <text
          x={x + width / 2}
          y={centerY + fontSize + 4}
          textAnchor="middle"
          dominantBaseline="middle"
          fill="#e2e8f0"
          fontSize={Math.max(10, fontSize - 2)}
          fontWeight={600}
          stroke="rgba(15, 23, 42, 0.6)"
          strokeWidth={2}
          paintOrder="stroke fill"
          style={{ pointerEvents: "none" }}
        >
          {siteLabel}
        </text>
      ) : null}
    </g>
  );
}
