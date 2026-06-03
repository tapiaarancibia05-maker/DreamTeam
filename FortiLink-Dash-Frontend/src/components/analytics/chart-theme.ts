/** Paleta alineada con --chart-* en globals.css */
export const CHART_COLORS = [
  "hsl(221, 94%, 54%)",
  "hsl(191, 74%, 60%)",
  "hsl(160, 60%, 45%)",
  "hsl(280, 65%, 60%)",
  "hsl(340, 75%, 55%)",
  "hsl(45, 93%, 47%)",
  "hsl(199, 89%, 48%)",
  "hsl(142, 71%, 45%)",
];

export const CHART_GRID = "hsl(205, 14%, 22%)";
export const CHART_AXIS = "hsl(205, 14%, 55%)";
export const CHART_TOOLTIP_BG = "hsl(205, 14%, 14%)";
export const CHART_TOOLTIP_BORDER = "hsl(205, 14%, 28%)";

export function colorAt(index: number): string {
  return CHART_COLORS[index % CHART_COLORS.length];
}
