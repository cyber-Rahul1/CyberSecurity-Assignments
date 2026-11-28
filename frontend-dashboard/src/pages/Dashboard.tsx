import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldAlert,
  Target,
  Radar,
  Bug,
  ArrowUpRight
} from 'lucide-react';
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend
} from 'recharts';
import { api } from '../services/api';
import { Target as TargetType, Scan, Finding } from '../types';
import { LoadingState, ErrorState } from '../components/CommonUI';
import { useTheme } from '../context/ThemeContext';

const SEVERITY_COLORS = {
  CRITICAL: '#ef4444',
  HIGH: '#f97316',
  MEDIUM: '#f59e0b',
  LOW: '#3b82f6',
  INFO: '#64748b',
};

export const Dashboard: React.FC = () => {
  const [targets, setTargets] = useState<TargetType[]>([]);
  const [scans, setScans] = useState<Scan[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { theme } = useTheme();

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [tList, sList, fList] = await Promise.all([
        api.getTargets(),
        api.getScans(),
        api.getFindings(),
      ]);
      setTargets(tList);
      setScans(sList);
      setFindings(fList);
    } catch (err: any) {
      setError(err.message || 'Failed to load security dashboard metrics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading) return <LoadingState message="Synthesizing SecOps posture and vulnerability feeds..." />;
  if (error) return <ErrorState message={error} onRetry={loadData} />;

  // Aggregates
  const totalFindings = findings.length;
  const criticalCount = findings.filter(f => f.severity === 'CRITICAL').length;
  const highCount = findings.filter(f => f.severity === 'HIGH').length;
  const mediumCount = findings.filter(f => f.severity === 'MEDIUM').length;
  const lowCount = findings.filter(f => f.severity === 'LOW').length;
  const infoCount = findings.filter(f => f.severity === 'INFO').length;

  const severityPieData = [
    { name: 'Critical', value: criticalCount, color: SEVERITY_COLORS.CRITICAL },
    { name: 'High', value: highCount, color: SEVERITY_COLORS.HIGH },
    { name: 'Medium', value: mediumCount, color: SEVERITY_COLORS.MEDIUM },
    { name: 'Low', value: lowCount, color: SEVERITY_COLORS.LOW },
    { name: 'Info', value: infoCount, color: SEVERITY_COLORS.INFO },
  ];

  // Category breakdown for bar chart
  const categoryMap: Record<string, number> = {};
  findings.forEach(f => {
    categoryMap[f.category] = (categoryMap[f.category] || 0) + 1;
  });
  const categoryBarData = Object.keys(categoryMap).map(cat => ({
    name: cat,
    findings: categoryMap[cat],
  })).sort((a, b) => b.findings - a.findings);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-app-main">Security Posture Overview</h1>
          <p className="text-xs text-app-muted mt-0.5">Real-time attack surface telemetry, scan velocity, and open exposures</p>
        </div>
        <div className="flex items-center gap-2">
          <Link
            to="/scans"
            className="px-3.5 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 rounded-lg text-xs font-semibold flex items-center gap-1.5 shadow-sm transition"
          >
            <Radar className="w-3.5 h-3.5" /> Launch Scan
          </Link>
          <Link
            to="/targets"
            className="px-3.5 py-2 card-bg hover:bg-slate-100 dark:hover:bg-slate-800 border app-border text-app-main rounded-lg text-xs font-medium transition"
          >
            + Add Target
          </Link>
        </div>
      </div>

      {/* Top 4 KPI Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl card-bg border app-border shadow-sm flex items-center gap-4">
          <div className="w-11 h-11 rounded-lg bg-red-500/10 border border-red-500/20 flex items-center justify-center text-red-500 dark:text-red-400">
            <ShieldAlert className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-medium text-app-dim uppercase tracking-wider font-mono">Critical Findings</p>
            <div className="flex items-baseline gap-2 mt-0.5">
              <span className="text-2xl font-bold text-app-main">{criticalCount}</span>
              <span className="text-[11px] text-red-500 font-medium">Immediate Action</span>
            </div>
          </div>
        </div>

        <div className="p-4 rounded-xl card-bg border app-border shadow-sm flex items-center gap-4">
          <div className="w-11 h-11 rounded-lg bg-orange-500/10 border border-orange-500/20 flex items-center justify-center text-orange-500 dark:text-orange-400">
            <Bug className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-medium text-app-dim uppercase tracking-wider font-mono">Total Open Vulns</p>
            <div className="flex items-baseline gap-2 mt-0.5">
              <span className="text-2xl font-bold text-app-main">{totalFindings}</span>
              <span className="text-[11px] text-app-muted font-medium">Across {targets.length} targets</span>
            </div>
          </div>
        </div>

        <div className="p-4 rounded-xl card-bg border app-border shadow-sm flex items-center gap-4">
          <div className="w-11 h-11 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-500 dark:text-emerald-400">
            <Target className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-medium text-app-dim uppercase tracking-wider font-mono">Protected Targets</p>
            <div className="flex items-baseline gap-2 mt-0.5">
              <span className="text-2xl font-bold text-app-main">{targets.length}</span>
              <span className="text-[11px] text-emerald-600 dark:text-emerald-400 font-medium">100% Monitored</span>
            </div>
          </div>
        </div>

        <div className="p-4 rounded-xl card-bg border app-border shadow-sm flex items-center gap-4">
          <div className="w-11 h-11 rounded-lg bg-sky-500/10 border border-sky-500/20 flex items-center justify-center text-sky-500 dark:text-sky-400">
            <Radar className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-medium text-app-dim uppercase tracking-wider font-mono">Active Scans</p>
            <div className="flex items-baseline gap-2 mt-0.5">
              <span className="text-2xl font-bold text-app-main">
                {scans.filter(s => s.status === 'RUNNING').length}
              </span>
              <span className="text-[11px] text-sky-500 font-medium animate-pulse">Running live</span>
            </div>
          </div>
        </div>
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Chart 1: Severity Distribution (Pie) */}
        <div className="p-5 rounded-xl card-bg border app-border shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-semibold text-app-main">Vulnerability Severity Distribution</h2>
              <p className="text-xs text-app-muted">Breakdown by CVSS risk tier</p>
            </div>
            <span className="text-xs font-mono font-medium text-emerald-600 dark:text-emerald-400">{totalFindings} Total</span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={severityPieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={85}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {severityPieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} stroke={theme === 'dark' ? '#0d1424' : '#ffffff'} strokeWidth={2} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: theme === 'dark' ? '#111827' : '#ffffff',
                    borderColor: theme === 'dark' ? '#374151' : '#e2e8f0',
                    color: theme === 'dark' ? '#f9fafb' : '#0f172a',
                    borderRadius: '8px',
                    fontSize: '12px'
                  }}
                />
                <Legend
                  formatter={(value) => <span className="text-xs text-app-main">{value}</span>}
                  layout="horizontal"
                  verticalAlign="bottom"
                  align="center"
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Chart 2: Category Breakdown (Bar) */}
        <div className="p-5 rounded-xl card-bg border app-border shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-semibold text-app-main">Top Vulnerability Categories</h2>
              <p className="text-xs text-app-muted">OWASP & CWE frequency across active assets</p>
            </div>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={categoryBarData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                <XAxis
                  dataKey="name"
                  stroke={theme === 'dark' ? '#64748b' : '#94a3b8'}
                  fontSize={10}
                  tickLine={false}
                  angle={-20}
                  textAnchor="end"
                />
                <YAxis stroke={theme === 'dark' ? '#64748b' : '#94a3b8'} fontSize={10} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: theme === 'dark' ? '#111827' : '#ffffff',
                    borderColor: theme === 'dark' ? '#374151' : '#e2e8f0',
                    color: theme === 'dark' ? '#f9fafb' : '#0f172a',
                    borderRadius: '8px',
                    fontSize: '12px'
                  }}
                  itemStyle={{ color: '#10b981' }}
                />
                <Bar dataKey="findings" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Scans Table */}
      <div className="p-5 rounded-xl card-bg border app-border shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-sm font-semibold text-app-main">Recent Security Scans</h2>
            <p className="text-xs text-app-muted">Latest automated and on-demand scanner executions</p>
          </div>
          <Link to="/scans" className="text-xs text-emerald-600 dark:text-emerald-400 hover:underline font-medium flex items-center gap-1">
            View All Scans <ArrowUpRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-app-muted">
            <thead className="table-header-bg border-b app-border text-app-dim font-mono uppercase text-[10px]">
              <tr>
                <th className="py-2.5 px-3">Target</th>
                <th className="py-2.5 px-3">Profile</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3">Progress</th>
                <th className="py-2.5 px-3">Severity Findings</th>
                <th className="py-2.5 px-3 text-right">Started</th>
              </tr>
            </thead>
            <tbody className="divide-y app-border-subtle font-sans">
              {scans.slice(0, 5).map((scan) => (
                <tr key={scan.id} className="table-row-hover transition">
                  <td className="py-3 px-3">
                    <span className="font-medium text-app-main block">{scan.targetName}</span>
                    <span className="text-[11px] text-app-dim font-mono truncate max-w-xs block">{scan.targetUrl}</span>
                  </td>
                  <td className="py-3 px-3 font-mono text-[11px] text-app-muted">{scan.scanType}</td>
                  <td className="py-3 px-3">
                    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[11px] font-medium border ${
                      scan.status === 'RUNNING'
                        ? 'bg-sky-500/10 text-sky-600 dark:text-sky-400 border-sky-500/30'
                        : scan.status === 'COMPLETED'
                        ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30'
                        : scan.status === 'FAILED'
                        ? 'bg-red-500/10 text-red-600 dark:text-red-400 border-red-500/30'
                        : 'bg-slate-500/10 text-slate-600 dark:text-slate-400 border-slate-500/30'
                    }`}>
                      {scan.status === 'RUNNING' && <span className="w-1.5 h-1.5 rounded-full bg-sky-400 animate-ping" />}
                      {scan.status}
                    </span>
                  </td>
                  <td className="py-3 px-3">
                    <div className="w-24 subtle-bg rounded-full h-1.5 overflow-hidden border app-border">
                      <div
                        className={`h-full ${scan.status === 'RUNNING' ? 'bg-sky-400 animate-pulse' : 'bg-emerald-500'}`}
                        style={{ width: `${scan.progress}%` }}
                      />
                    </div>
                    <span className="text-[10px] text-app-dim mt-1 block">{scan.progress}%</span>
                  </td>
                  <td className="py-3 px-3">
                    <div className="flex items-center gap-1.5 font-mono text-[10px]">
                      {scan.criticalCount > 0 && <span className="text-red-600 dark:text-red-400 font-bold">{scan.criticalCount}C</span>}
                      {scan.highCount > 0 && <span className="text-orange-600 dark:text-orange-400">{scan.highCount}H</span>}
                      {scan.mediumCount > 0 && <span className="text-amber-600 dark:text-amber-400">{scan.mediumCount}M</span>}
                      {scan.lowCount > 0 && <span className="text-blue-600 dark:text-blue-400">{scan.lowCount}L</span>}
                      {scan.criticalCount + scan.highCount + scan.mediumCount + scan.lowCount === 0 && (
                        <span className="text-app-dim">None detected</span>
                      )}
                    </div>
                  </td>
                  <td className="py-3 px-3 text-right text-app-dim font-mono text-[11px]">
                    {new Date(scan.startedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
