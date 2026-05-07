import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Layout    from './components/Layout/Layout';
import Dashboard from './pages/Dashboard';
import Anomalies from './pages/Anomalies';
import Forecasting from './pages/Forecasting';
import ZoneDetail  from './pages/ZoneDetail';
import MeterDetail from './pages/MeterDetail';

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
            <Route path="/dashboard"         element={<Dashboard />} />
            <Route path="/anomalies"         element={<Anomalies />} />
            <Route path="/forecasting"       element={<Forecasting />} />
            <Route path="/zones/:zoneId"     element={<ZoneDetail />} />
            <Route path="/meters/:meterId"   element={<MeterDetail />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
