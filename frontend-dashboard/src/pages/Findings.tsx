import React, { useEffect, useState, useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  Search,
  ArrowUpDown,
  Bug,
  ExternalLink,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import { api } from '../services/api';
import { Finding, Severity } from '../types';
import { SeverityBadge, StatusBadge, LoadingState, ErrorState, EmptyState } from '../components/CommonUI';

type SortColumn = 'severity' | 'title' | 'targetName' | 'cvss' | 'status' | 'discoveredAt';

const SEVERITY_WEIGHT: Record<Severity, number> = {
  CRITICAL: 5,
  HIGH: 4,
  MEDIUM: 3,
  LOW: 2,
  INFO: 1,
};

export const Findings: React.FC = () => {
  const [findings, setFindings] = useState<Finding[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters & Search
  const [searchQuery, setSearchQuery] = useState('');
  const [severityFilter, setSeverityFilter] = useState<string>('ALL');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [categoryFilter, setCategoryFilter] = useState<string>('ALL');

  // Sorting across EVERY column
  const [sortField, setSortField] = useState<SortColumn>('cvss');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');

  // Pagination
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 10;

  const loadFindings = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getFindings();
      setFindings(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load vulnerability findings.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFindings();
  }, []);

  // Filtered & Sorted Data
  const filteredFindings = useMemo(() => {
    return findings
      .filter((f) => {
        const matchesSearch =
          f.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
          f.cwe.toLowerCase().includes(searchQuery.toLowerCase()) ||
          f.path.toLowerCase().includes(searchQuery.toLowerCase()) ||
          f.targetName.toLowerCase().includes(searchQuery.toLowerCase());

        const matchesSeverity = severityFilter === 'ALL' || f.severity === severityFilter;
        const matchesStatus = statusFilter === 'ALL' || f.status === statusFilter;
        const matchesCategory = categoryFilter === 'ALL' || f.category === categoryFilter;

        return matchesSearch && matchesSeverity && matchesStatus && matchesCategory;
      })
      .sort((a, b) => {
        let comp = 0;
        switch (sortField) {
          case 'severity':
            comp = SEVERITY_WEIGHT[a.severity] - SEVERITY_WEIGHT[b.severity];
            break;
          case 'cvss':
            comp = a.cvss - b.cvss;
            break;
          case 'targetName':
            comp = a.targetName.localeCompare(b.targetName);
            break;
          case 'status':
            comp = a.status.localeCompare(b.status);
            break;
          case 'discoveredAt':
            comp = new Date(a.discoveredAt).getTime() - new Date(b.discoveredAt).getTime();
            break;
          case 'title':
          default:
            comp = a.title.localeCompare(b.title);
            break;
        }
        return sortOrder === 'desc' ? -comp : comp;
      });
  }, [findings, searchQuery, severityFilter, statusFilter, categoryFilter, sortField, sortOrder]);

  const totalPages = Math.ceil(filteredFindings.length / pageSize) || 1;
  const paginatedFindings = useMemo(() => {
    const start = (currentPage - 1) * pageSize;
    return filteredFindings.slice(start, start + pageSize);
  }, [filteredFindings, currentPage, pageSize]);

  // Handle column sorting toggle
  const toggleSort = (field: SortColumn) => {
    if (sortField === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortOrder('desc');
    }
  };

  // Reset page to 1 whenever any filter changes
  const handleFilterChange = (setter: React.Dispatch<React.SetStateAction<string>>, val: string) => {
    setter(val);
    setCurrentPage(1);
  };

  if (loading) return <LoadingState message="Fetching confirmed vulnerabilities and triage records..." />;
  if (error) return <ErrorState message={error} onRetry={loadFindings} />;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-app-main flex items-center gap-2">
            <Bug className="w-6 h-6 text-emerald-500 dark:text-emerald-400" /> Vulnerability Findings
          </h1>
          <p className="text-xs text-app-muted mt-0.5">
            Exploits, software weaknesses, and security misconfigurations identified across authorized perimeter
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="px-3 py-1.5 rounded-lg subtle-bg border app-border text-xs font-mono text-app-muted font-medium">
            {filteredFindings.length} of {findings.length} findings
          </span>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="p-4 rounded-xl card-bg border app-border shadow-sm space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {/* Search */}
          <div className="relative">
            <Search className="w-4 h-4 text-app-dim absolute left-3 top-2.5" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => handleFilterChange(setSearchQuery, e.target.value)}
              placeholder="Search title, CWE, path, target..."
              className="w-full input-bg border app-border rounded-lg pl-9 pr-3 py-1.5 text-xs text-app-main placeholder-slate-400 focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
            />
          </div>

          {/* Severity filter */}
          <div className="flex items-center gap-2">
            <span className="text-[11px] text-app-muted font-mono">Severity:</span>
            <select
              value={severityFilter}
              onChange={(e) => handleFilterChange(setSeverityFilter, e.target.value)}
              className="flex-1 input-bg border app-border rounded-lg px-2 py-1.5 text-xs text-app-main focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
            >
              <option value="ALL">All Severities</option>
              <option value="CRITICAL">Critical</option>
              <option value="HIGH">High</option>
              <option value="MEDIUM">Medium</option>
              <option value="LOW">Low</option>
              <option value="INFO">Info</option>
            </select>
          </div>

          {/* Status filter */}
          <div className="flex items-center gap-2">
            <span className="text-[11px] text-app-muted font-mono">Status:</span>
            <select
              value={statusFilter}
              onChange={(e) => handleFilterChange(setStatusFilter, e.target.value)}
              className="flex-1 input-bg border app-border rounded-lg px-2 py-1.5 text-xs text-app-main focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
            >
              <option value="ALL">All Statuses</option>
              <option value="OPEN">Open</option>
              <option value="CONFIRMED">Confirmed</option>
              <option value="IN_PROGRESS">In Progress</option>
              <option value="RESOLVED">Resolved</option>
              <option value="FALSE_POSITIVE">False Positive</option>
            </select>
          </div>

          {/* Category filter */}
          <div className="flex items-center gap-2">
            <span className="text-[11px] text-app-muted font-mono">Category:</span>
            <select
              value={categoryFilter}
              onChange={(e) => handleFilterChange(setCategoryFilter, e.target.value)}
              className="flex-1 input-bg border app-border rounded-lg px-2 py-1.5 text-xs text-app-main focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
            >
              <option value="ALL">All Categories</option>
              <option value="INJECTION">Injection</option>
              <option value="AUTH">Authentication</option>
              <option value="BROKEN_ACCESS">Broken Access</option>
              <option value="SSRF">SSRF</option>
              <option value="XSS">XSS</option>
              <option value="CONFIG">Misconfiguration</option>
              <option value="CRYPTOGRAPHIC">Cryptographic</option>
              <option value="DISCLOSURE">Information Disclosure</option>
            </select>
          </div>
        </div>
      </div>

      {/* Findings Table */}
      {paginatedFindings.length === 0 ? (
        <EmptyState
          title="No Matching Vulnerabilities"
          description="Adjust your search criteria or clear your active filters to review other findings."
          action={
            <button
              onClick={() => {
                setSearchQuery('');
                setSeverityFilter('ALL');
                setStatusFilter('ALL');
                setCategoryFilter('ALL');
                setCurrentPage(1);
              }}
              className="px-3 py-1.5 card-bg text-app-main text-xs rounded-lg border app-border hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
            >
              Reset All Filters
            </button>
          }
        />
      ) : (
        <div className="rounded-xl card-bg border app-border shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-app-muted">
              <thead className="table-header-bg border-b app-border text-app-dim font-mono uppercase text-[10px]">
                <tr>
                  <th
                    className="py-3 px-4 cursor-pointer hover:text-app-main transition select-none"
                    onClick={() => toggleSort('severity')}
                  >
                    <span className="flex items-center gap-1">
                      Severity <ArrowUpDown className="w-3 h-3" />
                    </span>
                  </th>
                  <th
                    className="py-3 px-4 cursor-pointer hover:text-app-main transition select-none"
                    onClick={() => toggleSort('title')}
                  >
                    <span className="flex items-center gap-1">
                      Title & Affected Endpoint <ArrowUpDown className="w-3 h-3" />
                    </span>
                  </th>
                  <th
                    className="py-3 px-4 cursor-pointer hover:text-app-main transition select-none"
                    onClick={() => toggleSort('targetName')}
                  >
                    <span className="flex items-center gap-1">
                      Target <ArrowUpDown className="w-3 h-3" />
                    </span>
                  </th>
                  <th
                    className="py-3 px-4 cursor-pointer hover:text-app-main transition select-none"
                    onClick={() => toggleSort('cvss')}
                  >
                    <span className="flex items-center gap-1">
                      CVSS <ArrowUpDown className="w-3 h-3" />
                    </span>
                  </th>
                  <th
                    className="py-3 px-4 cursor-pointer hover:text-app-main transition select-none"
                    onClick={() => toggleSort('status')}
                  >
                    <span className="flex items-center gap-1">
                      Status <ArrowUpDown className="w-3 h-3" />
                    </span>
                  </th>
                  <th
                    className="py-3 px-4 cursor-pointer hover:text-app-main transition select-none"
                    onClick={() => toggleSort('discoveredAt')}
                  >
                    <span className="flex items-center gap-1">
                      Discovered <ArrowUpDown className="w-3 h-3" />
                    </span>
                  </th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y app-border-subtle font-sans">
                {paginatedFindings.map((finding) => (
                  <tr key={finding.id} className="table-row-hover transition">
                    <td className="py-3 px-4">
                      <SeverityBadge severity={finding.severity} />
                    </td>
                    <td className="py-3 px-4 max-w-md">
                      <Link
                        to={`/findings/${finding.id}`}
                        className="font-medium text-app-main hover:text-emerald-500 dark:hover:text-emerald-400 transition block truncate"
                      >
                        {finding.title}
                      </Link>
                      <div className="flex items-center gap-2 mt-1 text-[11px] text-app-dim font-mono">
                        <span className="px-1.5 py-0.2 subtle-bg rounded text-app-main font-bold border app-border">{finding.method}</span>
                        <span className="text-app-muted truncate">{finding.path}</span>
                        <span className="text-app-dim">•</span>
                        <span className="text-app-muted">{finding.cwe}</span>
                      </div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-medium text-app-main block truncate">{finding.targetName}</span>
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={`font-mono font-bold text-xs ${
                          finding.cvss >= 9.0
                            ? 'text-red-600 dark:text-red-400'
                            : finding.cvss >= 7.0
                            ? 'text-orange-600 dark:text-orange-400'
                            : finding.cvss >= 4.0
                            ? 'text-amber-600 dark:text-amber-400'
                            : 'text-blue-600 dark:text-blue-400'
                        }`}
                      >
                        {finding.cvss.toFixed(1)}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <StatusBadge status={finding.status} />
                    </td>
                    <td className="py-3 px-4 font-mono text-[11px] text-app-dim">
                      {new Date(finding.discoveredAt).toLocaleDateString([], {
                        month: 'short',
                        day: 'numeric',
                      })}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <Link
                        to={`/findings/${finding.id}`}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded subtle-bg hover:bg-slate-200 dark:hover:bg-slate-700 text-app-main text-xs font-medium border app-border transition"
                      >
                        Triage <ExternalLink className="w-3 h-3" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination Footer */}
          <div className="px-4 py-3 table-header-bg border-t app-border flex items-center justify-between text-xs text-app-muted">
            <div>
              Showing <span className="text-app-main font-semibold">{(currentPage - 1) * pageSize + 1}</span> to{' '}
              <span className="text-app-main font-semibold">
                {Math.min(currentPage * pageSize, filteredFindings.length)}
              </span>{' '}
              of <span className="text-app-main font-semibold">{filteredFindings.length}</span> results
            </div>
            <div className="flex items-center gap-1.5">
              <button
                disabled={currentPage <= 1}
                onClick={() => setCurrentPage((p) => Math.max(p - 1, 1))}
                className="p-1 rounded subtle-bg border app-border text-app-main disabled:opacity-40 hover:bg-slate-200 dark:hover:bg-slate-700 transition cursor-pointer"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <span className="px-2 font-mono text-xs text-app-main">
                Page {currentPage} of {totalPages}
              </span>
              <button
                disabled={currentPage >= totalPages}
                onClick={() => setCurrentPage((p) => Math.min(p + 1, totalPages))}
                className="p-1 rounded subtle-bg border app-border text-app-main disabled:opacity-40 hover:bg-slate-200 dark:hover:bg-slate-700 transition cursor-pointer"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
