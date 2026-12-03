export const formatNumber = (value) => new Intl.NumberFormat("en-US").format(value ?? 0);
export const formatCompact = (value) => new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 }).format(value ?? 0);
export const formatPercent = (value) => value == null ? "N/A" : `${Number(value).toFixed(value < 1 ? 2 : 1)}%`;
export const formatCurrency = (value) => new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 2 }).format(value ?? 0);
export const formatDate = (value) => value ? new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }).format(new Date(`${value}T00:00:00Z`)) : "—";
