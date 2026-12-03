function queryString(filters) {
  const params = new URLSearchParams();
  const map = { service: filters.service, start_date: filters.startDate, end_date: filters.endDate, search: filters.search };
  Object.entries(map).forEach(([key, value]) => { if (value) params.set(key, value); });
  const query = params.toString();
  return query ? `?${query}` : "";
}

async function request(path, signal) {
  const response = await fetch(path, { signal });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.detail || "The dashboard data could not be loaded.");
  return payload;
}

export async function getDashboardData(filters, signal) {
  const query = queryString(filters);
  const [services, summary, trends, performance, insights, quality] = await Promise.all([
    request("/api/services", signal),
    request(`/api/summary${query}`, signal),
    request(`/api/trends${query}`, signal),
    request(`/api/service-performance${query}`, signal),
    request(`/api/insights${query}`, signal),
    request("/api/data-quality", signal),
  ]);
  return { services, summary, trends, performance, insights, quality };
}
