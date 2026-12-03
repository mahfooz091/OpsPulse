import { useEffect, useState } from "react";
import { getDashboardData } from "../services/api";

export function useDashboardData(filters, refreshKey) {
  const [state, setState] = useState({ loading: true, error: null, data: null });
  useEffect(() => {
    const controller = new AbortController();
    setState((current) => ({ ...current, loading: true, error: null }));
    getDashboardData(filters, controller.signal)
      .then((data) => setState({ loading: false, error: null, data }))
      .catch((error) => {
        if (error.name !== "AbortError") setState({ loading: false, error: error.message, data: null });
      });
    return () => controller.abort();
  }, [filters.service, filters.startDate, filters.endDate, filters.search, refreshKey]);
  return state;
}
