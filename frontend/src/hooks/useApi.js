import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../utils/api';

// ── Dashboard ─────────────────────────────────────────────────────────────
export function useDashboardSummary() {
  return useQuery({
    queryKey: ['dashboard', 'summary'],
    queryFn: () => api.get('/dashboard/summary'),
    refetchInterval: 30_000,
    staleTime: 20_000,
  });
}

export function useZoneRiskMap() {
  return useQuery({
    queryKey: ['dashboard', 'zone-risk-map'],
    queryFn: () => api.get('/dashboard/zone-risk-map'),
    refetchInterval: 60_000,
  });
}

// ── Anomalies ─────────────────────────────────────────────────────────────
export function useAnomalies(filters = {}) {
  // Only pass non-empty filter values
  const cleanFilters = Object.fromEntries(
    Object.entries(filters).filter(([, v]) => v !== '' && v != null)
  );
  return useQuery({
    queryKey: ['anomalies', cleanFilters],
    queryFn: () => api.get('/anomalies', { params: cleanFilters }),
    keepPreviousData: true,
  });
}

export function useAnomalyDetail(alertId) {
  return useQuery({
    queryKey: ['anomaly', alertId],
    queryFn: () => api.get(`/anomalies/${alertId}`),
    enabled: !!alertId,
  });
}

export function useUpdateAlertStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ alertId, status, notes }) =>
      api.patch(`/anomalies/${alertId}/feedback`, { status, inspector_feedback: notes }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['anomalies'] }),
  });
}

export function useGenerateBrief() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (alertId) => api.post(`/anomalies/${alertId}/generate-brief`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['anomalies'] }),
  });
}

// ── Forecasts ─────────────────────────────────────────────────────────────
// Returns array of { zone_id, zone_name, points: [{time, predicted_kwh, lower_bound, upper_bound}] }
export function useAllZoneForecasts() {
  return useQuery({
    queryKey: ['forecasts', 'all'],
    queryFn: () => api.get('/forecasts/zones/all/latest'),
    staleTime: 60_000,
  });
}

// Returns ZoneForecastResponse: { zone_id, zone_name, forecasts, actual_vs_predicted }
export function useZoneForecast(zoneId, horizon = '24h') {
  return useQuery({
    queryKey: ['forecast', zoneId, horizon],
    queryFn: () => api.get(`/forecasts/zone/${zoneId}`, { params: { horizon } }),
    enabled: !!zoneId,
  });
}

// ── Meters ────────────────────────────────────────────────────────────────
export function useMeters(filters = {}) {
  const cleanFilters = Object.fromEntries(
    Object.entries(filters).filter(([, v]) => v !== '' && v != null)
  );
  return useQuery({
    queryKey: ['meters', cleanFilters],
    queryFn: () => api.get('/meters', { params: cleanFilters }),
    keepPreviousData: true,
  });
}

// Single meter detail — GET /meters/{meterId}
export function useMeter(meterId) {
  return useQuery({
    queryKey: ['meter', meterId],
    queryFn: () => api.get(`/meters/${meterId}`),
    enabled: !!meterId,
  });
}

// Meter readings — GET /meters/{meterId}/readings
// Returns MeterReadingsResponse: { meter_id, meter_number, readings, peer_average }
export function useMeterReadings(meterId, hours = 48) {
  const end = new Date().toISOString();
  const start = new Date(Date.now() - hours * 3600 * 1000).toISOString();
  return useQuery({
    queryKey: ['meter-readings', meterId, hours],
    queryFn: () => api.get(`/meters/${meterId}/readings`, { params: { start, end } }),
    enabled: !!meterId,
  });
}

// ── Zones ─────────────────────────────────────────────────────────────────
export function useZones() {
  return useQuery({
    queryKey: ['zones'],
    queryFn: () => api.get('/zones'),
    staleTime: 60_000,
  });
}

export function useZone(zoneId) {
  return useQuery({
    queryKey: ['zone', zoneId],
    queryFn: () => api.get(`/zones/${zoneId}`),
    enabled: !!zoneId,
  });
}
