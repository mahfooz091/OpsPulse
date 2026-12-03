import { useEffect, useState } from "react";
import { getDashboardData } from "../services/api";

export function useDashboardData(filters, refreshKey) {
  const [state, setState] = useState({ loading: true, error: null, data: null });
  const { service, startDate, endDate, search } = filters;
  useEffect(() => {
    const controller = new AbortController();
    setState((current) => ({ ...current, loading: true, error: null }));
    getDashboardData({ service, startDate, endDate, search }, controller.signal)
      .then((data) => { if (!controller.signal.aborted) setState({ loading: false, error: null, data }); })
      .catch((error) => {
        if (error.name !== "AbortError") setState({ loading: false, error: error.message, data: null });
      });
    return () => controller.abort();
  }, [service, startDate, endDate, search, refreshKey]);
  return state;
}
