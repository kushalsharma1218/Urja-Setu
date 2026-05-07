import { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Layout    from './components/Layout/Layout';

const Dashboard = lazy(() => import('./pages/Dashboard'));
const Anomalies = lazy(() => import('./pages/Anomalies'));
const Forecasting = lazy(() => import('./pages/Forecasting'));
const Zones = lazy(() => import('./pages/Zones'));
const ZoneDetail = lazy(() => import('./pages/ZoneDetail'));
const MeterDetail = lazy(() => import('./pages/MeterDetail'));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 30_000, retry: 2, refetchOnWindowFocus: false },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="/dashboard" element={<Suspense fallback={<div className="page-header__subtitle">Loading dashboard…</div>}><Dashboard /></Suspense>} />
            <Route path="/anomalies" element={<Suspense fallback={<div className="page-header__subtitle">Loading anomalies…</div>}><Anomalies /></Suspense>} />
            <Route path="/forecasting" element={<Suspense fallback={<div className="page-header__subtitle">Loading forecasts…</div>}><Forecasting /></Suspense>} />
            <Route path="/zones" element={<Suspense fallback={<div className="page-header__subtitle">Loading zones…</div>}><Zones /></Suspense>} />
            <Route path="/zones/:zoneId" element={<Suspense fallback={<div className="page-header__subtitle">Loading zone detail…</div>}><ZoneDetail /></Suspense>} />
            <Route path="/meters/:meterId" element={<Suspense fallback={<div className="page-header__subtitle">Loading meter detail…</div>}><MeterDetail /></Suspense>} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
