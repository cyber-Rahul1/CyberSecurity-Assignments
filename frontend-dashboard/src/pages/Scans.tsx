import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Radar,
  RefreshCw,
  Plus,
  X,
  AlertTriangle,
  ArrowRight
} from 'lucide-react';
import { api } from '../services/api';
import { Scan, Target } from '../types';
import { LoadingState, ErrorState, EmptyState } from '../components/CommonUI';

export const Scans: React.FC = () => {
  const [scans, setScans] = useState<Scan[]>([]);
  const [targets, setTargets] = useState<Target[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  // New Scan Modal State
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedTargetId, setSelectedTargetId] = useState('');
  const [scanType, setScanType] = useState<Scan['scanType']>('FULL');
  const [triggering, setTriggering] = useState(false);
  const [modalError, setModalError] = useState<string | null>(null);

  const loadScansAndTargets = async () => {
    setLoading(true);
    setError(null);
    try {
      const [sList, tList] = await Promise.all([api.getScans(), api.getTargets()]);
      setScans(sList);
      setTargets(tList);
      if (tList.length > 0) setSelectedTargetId(tList[0].id);
    } catch (err: any) {
      setError(err.message || 'Failed to load security scans telemetry.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadScansAndTargets();
  }, []);

  // Timer-based progress ticker for RUNNING scans
  useEffect(() => {
    const interval = setInterval(() => {
      setScans((prevScans) =>
        prevScans.map((s) => {
          if (s.status === 'RUNNING' && s.progress < 100) {
            const nextProgress = Math.min(s.progress + 4, 100);
            return {
              ...s,
              progress: nextProgress,
              status: nextProgress === 100 ? 'COMPLETED' : 'RUNNING',
            };
          }
          return s;
        })
      );
    }, 1500);
    return () => clearInterval(interval);
  }, []);

  const handleLaunchScan = async (e: React.FormEvent) => {
    e.preventDefault();
    setModalError(null);
    if (!selectedTargetId) {
      setModalError('Please choose an authorized target.');
      return;
    }

    setTriggering(true);
    try {
      const newScan = await api.triggerScan(selectedTargetId, scanType);
      setScans((prev) => [newScan, ...prev]);
      setModalOpen(false);
    } catch (err: any) {
      setModalError(err.message || 'Failed to dispatch scan agent.');
    } finally {
      setTriggering(false);
    }
  };

  const handleRowClick = (scan: Scan) => {
    if (scan.status === 'COMPLETED') {
      navigate('/findings');
    }
  };

  if (loading) return <LoadingState message="Polling active DAST scan agents and crawler nodes..." />;
  if (error) return <ErrorState message={error} onRetry={loadScansAndTargets} />;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-app-main flex items-center gap-2">
            <Radar className="w-6 h-6 text-emerald-500 dark:text-emerald-400" /> Security Scans & DAST Jobs
          </h1>
          <p className="text-xs text-app-muted mt-0.5">
            Real-time crawler execution across all required states (Queued, Running, Completed, Failed). Click completed scans to review findings.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={loadScansAndTargets}
            className="p-2 card-bg hover:bg-slate-100 dark:hover:bg-slate-800 text-app-muted rounded-lg border app-border transition cursor-pointer"
            title="Refresh Scan Status"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
          <button
            onClick={() => setModalOpen(true)}
            className="px-3.5 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 rounded-lg text-xs font-semibold flex items-center gap-1.5 shadow-sm transition cursor-pointer"
          >
            <Plus className="w-4 h-4" /> Trigger New Scan
          </button>
        </div>
      </div>

      {/* Scans Table */}
      {scans.length === 0 ? (
        <EmptyState
          title="No Scans Executed"
          description="Initiate an automated crawler scan against one of your verified targets."
          action={
            <button
              onClick={() => setModalOpen(true)}
              className="px-3.5 py-2 bg-emerald-500 text-slate-950 font-semibold text-xs rounded-lg hover:bg-emerald-400 cursor-pointer"
            >
              Trigger Scan
            </button>
          }
        />
      ) : (
        <div className="rounded-xl card-bg border app-border shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-app-muted">
              <thead className="table-header-bg border-b app-border text-app-dim font-mono uppercase text-[10px]">
                <tr>
                  <th className="py-3 px-4">Scan ID & Target</th>
                  <th className="py-3 px-4">Profile</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Live Execution Progress</th>
                  <th className="py-3 px-4">Vulnerability Telemetry</th>
                  <th className="py-3 px-4 text-right">Action / Navigate</th>
                </tr>
              </thead>
              <tbody className="divide-y app-border-subtle font-sans">
                {scans.map((scan) => {
                  const isCompleted = scan.status === 'COMPLETED';
                  return (
                    <tr
                      key={scan.id}
                      onClick={() => handleRowClick(scan)}
                      className={`transition ${
                        isCompleted
                          ? 'table-row-hover cursor-pointer'
                          : 'table-row-hover'
                      }`}
                    >
                      <td className="py-3.5 px-4">
                        <div className="font-semibold text-app-main flex items-center gap-1.5">
                          {scan.targetName}
                          {isCompleted && (
                            <span className="text-[10px] text-emerald-600 dark:text-emerald-400 font-normal flex items-center gap-0.5">
                              (View findings <ArrowRight className="w-2.5 h-2.5" />)
                            </span>
                          )}
                        </div>
                        <div className="text-[11px] font-mono text-app-dim flex items-center gap-2 mt-0.5">
                          <span>{scan.id}</span>
                          <span>•</span>
                          <span className="truncate max-w-xs">{scan.targetUrl}</span>
                        </div>
                      </td>
                      <td className="py-3.5 px-4">
                        <span className="font-mono text-xs px-2 py-0.5 rounded subtle-bg text-app-main border app-border">
                          {scan.scanType}
                        </span>
                      </td>
                      <td className="py-3.5 px-4">
                        <span
                          className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-medium border ${
                            scan.status === 'RUNNING'
                              ? 'bg-sky-500/10 text-sky-600 dark:text-sky-400 border-sky-500/30'
                              : scan.status === 'COMPLETED'
                              ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30'
                              : scan.status === 'FAILED'
                              ? 'bg-red-500/10 text-red-600 dark:text-red-400 border-red-500/30'
                              : scan.status === 'QUEUED'
                              ? 'bg-purple-500/10 text-purple-600 dark:text-purple-400 border-purple-500/30'
                              : 'bg-zinc-500/10 text-zinc-600 dark:text-zinc-400 border-zinc-500/30'
                          }`}
                        >
                          {scan.status === 'RUNNING' && <span className="w-1.5 h-1.5 rounded-full bg-sky-400 animate-ping" />}
                          {scan.status}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 min-w-[180px]">
                        <div className="w-full subtle-bg border app-border rounded-full h-2 overflow-hidden">
                          <div
                            className={`h-full transition-all duration-500 ${
                              scan.status === 'RUNNING'
                                ? 'bg-sky-400 animate-pulse'
                                : scan.status === 'COMPLETED'
                                ? 'bg-emerald-500'
                                : scan.status === 'FAILED'
                                ? 'bg-red-500'
                                : 'bg-slate-400'
                            }`}
                            style={{ width: `${scan.progress}%` }}
                          />
                        </div>
                        <div className="flex justify-between text-[10px] text-app-dim mt-1 font-mono">
                          <span>{scan.status === 'RUNNING' ? 'Fuzzing routes & payloads...' : scan.status}</span>
                          <span>{scan.progress}%</span>
                        </div>
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="flex items-center gap-2 font-mono text-[11px]">
                          <span className="text-red-600 dark:text-red-400 font-bold">{scan.criticalCount}C</span>
                          <span className="text-orange-600 dark:text-orange-400">{scan.highCount}H</span>
                          <span className="text-amber-600 dark:text-amber-400">{scan.mediumCount}M</span>
                          <span className="text-blue-600 dark:text-blue-400">{scan.lowCount}L</span>
                          <span className="text-app-dim">{scan.infoCount}I</span>
                        </div>
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        {isCompleted ? (
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              navigate('/findings');
                            }}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-600 dark:text-emerald-400 text-xs font-medium border border-emerald-500/30 transition cursor-pointer"
                          >
                            Findings <ArrowRight className="w-3 h-3" />
                          </button>
                        ) : (
                          <span className="font-mono text-[11px] text-app-dim">
                            {new Date(scan.startedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* New Scan Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md card-bg border app-border rounded-2xl shadow-2xl p-6 relative">
            <button
              onClick={() => setModalOpen(false)}
              className="absolute top-5 right-5 text-app-muted hover:text-app-main p-1 cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>

            <h2 className="text-lg font-bold text-app-main mb-1">Launch Security Scan</h2>
            <p className="text-xs text-app-muted mb-5">
              Select an authorized target and execution profile for dynamic penetration analysis.
            </p>

            {modalError && (
              <div className="mb-4 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 text-xs flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{modalError}</span>
              </div>
            )}

            <form onSubmit={handleLaunchScan} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-app-main mb-1">Target Endpoint</label>
                <select
                  value={selectedTargetId}
                  onChange={(e) => setSelectedTargetId(e.target.value)}
                  className="w-full input-bg border app-border rounded-lg px-3 py-2 text-xs text-app-main focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
                  required
                >
                  {targets.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name} ({t.environment} - {t.url})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-app-main mb-1">Scan Profile</label>
                <select
                  value={scanType}
                  onChange={(e) => setScanType(e.target.value as Scan['scanType'])}
                  className="w-full input-bg border app-border rounded-lg px-3 py-2 text-xs text-app-main focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
                >
                  <option value="FULL">Comprehensive Penetration Scan (All vectors)</option>
                  <option value="OWASP_TOP_10">OWASP Top 10 Security Audit</option>
                  <option value="API_FOCUSED">API Fuzzing & Schema Security Test</option>
                  <option value="QUICK">Surface Discovery & SSL/TLS Audit</option>
                </select>
              </div>

              <div className="p-3 rounded-lg subtle-bg border app-border text-[11px] text-app-muted leading-relaxed font-mono">
                Scanner agents will simulate authenticated payloads, SQL injections, and CSRF checks.
              </div>

              <div className="pt-3 flex items-center justify-end gap-2 border-t app-border">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-3.5 py-2 rounded-lg card-bg hover:bg-slate-100 dark:hover:bg-slate-800 text-app-muted text-xs font-medium transition cursor-pointer border app-border"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={triggering}
                  className="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-semibold transition cursor-pointer disabled:opacity-50 flex items-center gap-1.5"
                >
                  {triggering ? 'Dispatching...' : 'Start Scan Job'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
