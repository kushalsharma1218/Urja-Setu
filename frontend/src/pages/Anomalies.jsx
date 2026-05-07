import { useState, useMemo } from 'react';
import { Search, Filter, ChevronUp, ChevronDown, ChevronsUpDown } from 'lucide-react';
import SeverityBadge  from '../components/Cards/SeverityBadge';
import AnomalyDetail  from '../components/Anomalies/AnomalyDetail';
import { useAnomalies, useZones } from '../hooks/useApi';

const PAGE_SIZE = 15;

function SortIcon({ field, sortField, sortDir }) {
  if (sortField !== field) return <ChevronsUpDown size={12} style={{ opacity: 0.4 }} />;
  return sortDir === 'asc' ? <ChevronUp size={12} /> : <ChevronDown size={12} />;
}

export default function Anomalies() {
  const [filters, setFilters] = useState({ severity: '', status: '', zone_id: '' });
  const [search,  setSearch]  = useState('');
  const [page,    setPage]    = useState(1);
  const [sortField, setSortField] = useState('detected_at');
  const [sortDir,   setSortDir]   = useState('desc');
  const [selected,  setSelected]  = useState(null);

  const { data, isLoading } = useAnomalies(filters);
  const { data: zones }     = useZones();

  const rows = useMemo(() => {
    let list = data?.alerts ?? data ?? [];
    if (search) {
      const q = search.toLowerCase();
      list = list.filter(r =>
        r.meter_number?.toLowerCase().includes(q) ||
        r.zone_name?.toLowerCase().includes(q) ||
        r.anomaly_type?.toLowerCase().includes(q)
      );
    }
    list = [...list].sort((a, b) => {
      const av = a[sortField] ?? '', bv = b[sortField] ?? '';
      return sortDir === 'asc'
        ? String(av).localeCompare(String(bv))
        : String(bv).localeCompare(String(av));
    });
    return list;
  }, [data, search, sortField, sortDir]);

  const totalPages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const pageRows   = rows.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  function toggleSort(field) {
    if (sortField === field) setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    else { setSortField(field); setSortDir('desc'); }
  }

  function handleFilter(key, val) {
    setFilters(f => ({ ...f, [key]: val }));
    setPage(1);
  }

  const COLS = [
    { key: 'meter_number',    label: 'Meter' },
    { key: 'zone_name',       label: 'Zone' },
    { key: 'composite_score', label: 'Score' },
    { key: 'anomaly_type',    label: 'Type' },
    { key: 'severity',        label: 'Severity' },
    { key: 'status',          label: 'Status' },
    { key: 'detected_at',     label: 'Detected' },
  ];

  return (
    <div>
      <div className="page-header">
        <h1 className="page-header__title">Anomaly Detection</h1>
        <p className="page-header__subtitle">
          {rows.length.toLocaleString('en-IN')} anomalies detected · Click a row to inspect
        </p>
      </div>

      {/* Filter Bar */}
      <div className="filter-bar">
        <div style={{ position: 'relative' }}>
          <Search size={14} style={{
            position: 'absolute', left: 10, top: '50%',
            transform: 'translateY(-50%)', color: 'var(--text-muted)',
          }} />
          <input
            type="text"
            placeholder="Search meter, zone, type…"
            value={search}
            onChange={e => { setSearch(e.target.value); setPage(1); }}
            style={{ paddingLeft: 32 }}
          />
        </div>

        <select value={filters.severity} onChange={e => handleFilter('severity', e.target.value)}>
          <option value="">All Severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
        </select>

        <select value={filters.status} onChange={e => handleFilter('status', e.target.value)}>
          <option value="">All Statuses</option>
          <option value="open">Open</option>
          <option value="investigating">Investigating</option>
          <option value="resolved">Resolved</option>
          <option value="false_positive">False Positive</option>
        </select>

        <select value={filters.zone_id} onChange={e => handleFilter('zone_id', e.target.value)}>
          <option value="">All Zones</option>
          {(zones ?? []).map(z => (
            <option key={z.id} value={z.id}>{z.name}</option>
          ))}
        </select>

        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: '6px' }}>
          <Filter size={14} style={{ color: 'var(--text-muted)' }} />
          <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-muted)' }}>
            {rows.length} results
          </span>
        </div>
      </div>

      {/* Table */}
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ overflowX: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                {COLS.map(col => (
                  <th key={col.key} onClick={() => toggleSort(col.key)}>
                    <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                      {col.label}
                      <SortIcon field={col.key} sortField={sortField} sortDir={sortDir} />
                    </span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {isLoading ? (
                Array.from({ length: 8 }).map((_, i) => (
                  <tr key={i}>
                    {COLS.map(c => (
                      <td key={c.key}><div className="skeleton" style={{ height: 16, width: '80%' }} /></td>
                    ))}
                  </tr>
                ))
              ) : pageRows.length === 0 ? (
                <tr>
                  <td colSpan={COLS.length} style={{ textAlign: 'center', padding: '48px', color: 'var(--text-muted)' }}>
                    No anomalies match the current filters.
                  </td>
                </tr>
              ) : (
                pageRows.map(row => (
                  <tr
                    key={row.id}
                    onClick={() => setSelected(row)}
                    className={selected?.id === row.id ? 'row--selected' : ''}
                  >
                    <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent-primary)', fontSize: 'var(--font-size-xs)' }}>
                      {row.meter_number}
                    </td>
                    <td>{row.zone_name}</td>
                    <td>
                      <span style={{
                        fontWeight: 700,
                        color: row.composite_score >= 0.85
                          ? 'var(--status-critical)'
                          : row.composite_score >= 0.70
                          ? 'var(--status-high)'
                          : 'var(--status-medium)',
                      }}>
                        {row.composite_score?.toFixed(3)}
                      </span>
                    </td>
                    <td style={{ color: 'var(--text-secondary)', textTransform: 'capitalize' }}>
                      {row.anomaly_type?.replace(/_/g, ' ')}
                    </td>
                    <td><SeverityBadge severity={row.severity} /></td>
                    <td><SeverityBadge severity={row.status} /></td>
                    <td style={{ color: 'var(--text-muted)', fontSize: 'var(--font-size-xs)' }}>
                      {new Date(row.detected_at).toLocaleString('en-IN', { dateStyle: 'short', timeStyle: 'short' })}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="pagination" style={{ padding: 'var(--space-md) var(--space-lg)' }}>
          <span className="pagination__info">
            Showing {Math.min((page - 1) * PAGE_SIZE + 1, rows.length)}–{Math.min(page * PAGE_SIZE, rows.length)} of {rows.length}
          </span>
          <button className="btn btn--secondary btn--sm" onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}>
            Prev
          </button>
          {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
            const p = Math.max(1, Math.min(totalPages - 4, page - 2)) + i;
            return (
              <button
                key={p}
                className="btn btn--sm"
                style={{
                  background: p === page ? 'var(--accent-primary)' : 'var(--bg-tertiary)',
                  color: p === page ? '#fff' : 'var(--text-secondary)',
                  border: '1px solid var(--border-color)',
                }}
                onClick={() => setPage(p)}
              >
                {p}
              </button>
            );
          })}
          <button className="btn btn--secondary btn--sm" onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages}>
            Next
          </button>
        </div>
      </div>

      {/* Detail Panel */}
      {selected && (
        <AnomalyDetail anomaly={selected} onClose={() => setSelected(null)} />
      )}
    </div>
  );
}
