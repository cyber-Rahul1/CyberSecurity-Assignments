import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ArrowLeft,
  ShieldAlert,
  Bug,
  Terminal,
  CheckCircle2,
  ExternalLink
} from 'lucide-react';
import { api } from '../services/api';
import { Finding, FindingStatus } from '../types';
import { SeverityBadge, StatusBadge, LoadingState, ErrorState } from '../components/CommonUI';

export const FindingDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [finding, setFinding] = useState<Finding | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [statusFeedback, setStatusFeedback] = useState<string | null>(null);

  const loadFinding = async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.getFindingById(id);
      setFinding(data);
    } catch (err: any) {
      setError(err.message || 'Failed to retrieve finding details.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFinding();
  }, [id]);

  const handleStatusChange = async (newStatus: FindingStatus) => {
    if (!finding) return;
    setUpdatingStatus(true);
    setStatusFeedback(null);
    try {
      const updated = await api.updateFindingStatus(finding.id, newStatus);
      setFinding(updated);
      setStatusFeedback(`Status updated to ${newStatus.replace('_', ' ')}`);
      setTimeout(() => setStatusFeedback(null), 3000);
    } catch (err: any) {
      setStatusFeedback(`Update failed: ${err.message}`);
    } finally {
      setUpdatingStatus(false);
    }
  };

  if (loading) return <LoadingState message="Loading vulnerability deep dive, raw telemetry, and reproduction payloads..." />;
  if (error || !finding) return <ErrorState message={error || 'Finding not found.'} onRetry={loadFinding} />;

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Back button and quick actions */}
      <div className="flex items-center justify-between">
        <Link
          to="/findings"
          className="inline-flex items-center gap-2 text-xs font-medium text-app-muted hover:text-app-main transition"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Findings Listing
        </Link>
        {statusFeedback && (
          <span className="text-xs font-mono text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 px-3 py-1 rounded border border-emerald-500/20 font-medium">
            {statusFeedback}
          </span>
        )}
      </div>

      {/* Main Finding Banner */}
      <div className="p-6 rounded-xl card-bg border app-border shadow-sm space-y-4">
        <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
          <div className="space-y-2">
            <div className="flex items-center gap-2.5 flex-wrap">
              <SeverityBadge severity={finding.severity} />
              <StatusBadge status={finding.status} />
              <span className="px-2 py-0.5 rounded subtle-bg text-app-main font-mono text-xs border app-border font-medium">
                {finding.cwe}
              </span>
              <span className="px-2 py-0.5 rounded subtle-bg text-app-main font-mono text-xs border app-border font-medium">
                CVSS {finding.cvss.toFixed(1)}
              </span>
              <span className="px-2 py-0.5 rounded subtle-bg text-emerald-600 dark:text-emerald-400 font-mono text-xs border app-border font-bold">
                {finding.category}
              </span>
            </div>

            <h1 className="text-xl md:text-2xl font-bold text-app-main tracking-tight">{finding.title}</h1>

            <div className="flex items-center gap-3 text-xs text-app-muted font-mono flex-wrap">
              <span>Target: <strong className="text-app-main">{finding.targetName}</strong></span>
              <span>•</span>
              <span>Discovered: {new Date(finding.discoveredAt).toLocaleString()}</span>
              <span>•</span>
              <span>ID: {finding.id}</span>
            </div>
          </div>

          {/* Triage Status Selector */}
          <div className="p-3 rounded-lg subtle-bg border app-border shrink-0">
            <label className="block text-[11px] font-mono text-app-dim uppercase tracking-wider mb-1.5">
              Triage Status
            </label>
            <select
              value={finding.status}
              disabled={updatingStatus}
              onChange={(e) => handleStatusChange(e.target.value as FindingStatus)}
              className="input-bg border app-border text-xs text-app-main rounded-lg px-3 py-1.5 focus:outline-none focus:ring-1 focus:ring-emerald-500 cursor-pointer disabled:opacity-50 font-medium"
            >
              <option value="OPEN">Open (Unresolved)</option>
              <option value="CONFIRMED">Confirmed Bug</option>
              <option value="IN_PROGRESS">Remediation In Progress</option>
              <option value="RESOLVED">Resolved & Verified</option>
              <option value="FALSE_POSITIVE">Mark False Positive</option>
            </select>
          </div>
        </div>
      </div>

      {/* Grid: Details, Vulnerability Overview, Evidence */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Cols: Description, Impact, Remediation */}
        <div className="lg:col-span-2 space-y-6">
          {/* Affected Location */}
          <div className="p-5 rounded-xl card-bg border app-border shadow-sm space-y-2">
            <h2 className="text-xs font-semibold text-app-dim uppercase tracking-wider font-mono">
              Vulnerable Location / Endpoint
            </h2>
            <div className="flex items-center gap-2 p-2.5 rounded-lg subtle-bg font-mono text-xs border app-border overflow-x-auto">
              <span className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-600 dark:text-emerald-400 font-bold">{finding.method}</span>
              <span className="text-app-main">{finding.path}</span>
            </div>
          </div>

          {/* Overview & Impact */}
          <div className="p-5 rounded-xl card-bg border app-border shadow-sm space-y-4">
            <div>
              <h2 className="text-sm font-semibold text-app-main mb-1.5 flex items-center gap-2">
                <Bug className="w-4 h-4 text-emerald-500 dark:text-emerald-400" /> Vulnerability Description
              </h2>
              <p className="text-xs text-app-muted leading-relaxed">{finding.description}</p>
            </div>

            <div className="pt-3 border-t app-border">
              <h2 className="text-sm font-semibold text-app-main mb-1.5 flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-red-500 dark:text-red-400" /> Security Impact
              </h2>
              <p className="text-xs text-app-muted leading-relaxed">{finding.impact}</p>
            </div>
          </div>

          {/* Remediation Guide */}
          <div className="p-5 rounded-xl card-bg border app-border shadow-sm space-y-3">
            <h2 className="text-sm font-semibold text-app-main flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-500 dark:text-emerald-400" /> Recommended Remediation
            </h2>
            <p className="text-xs text-app-muted leading-relaxed">{finding.remediation}</p>
          </div>

          {/* Raw Evidence Inspection */}
          <div className="p-5 rounded-xl card-bg border app-border shadow-sm space-y-4">
            <h2 className="text-sm font-semibold text-app-main flex items-center gap-2">
              <Terminal className="w-4 h-4 text-sky-500 dark:text-sky-400" /> Exploitation Evidence & Payloads
            </h2>

            {/* Proof payload if any */}
            {finding.evidence.proofPayload && (
              <div>
                <span className="text-[11px] font-mono text-app-dim uppercase tracking-wide block mb-1">
                  PoC Proof Payload:
                </span>
                <pre className="p-3 rounded-lg subtle-bg border app-border font-mono text-xs text-amber-600 dark:text-amber-300 overflow-x-auto whitespace-pre-wrap">
                  {finding.evidence.proofPayload}
                </pre>
              </div>
            )}

            {/* HTTP Request */}
            <div>
              <span className="text-[11px] font-mono text-app-dim uppercase tracking-wide block mb-1">
                HTTP Request:
              </span>
              <pre className="p-3 rounded-lg subtle-bg border app-border font-mono text-xs text-app-main overflow-x-auto whitespace-pre-wrap">
                {finding.evidence.request}
              </pre>
            </div>

            {/* HTTP Response */}
            <div>
              <span className="text-[11px] font-mono text-app-dim uppercase tracking-wide block mb-1">
                HTTP Response:
              </span>
              <pre className="p-3 rounded-lg subtle-bg border app-border font-mono text-xs text-app-main overflow-x-auto whitespace-pre-wrap">
                {finding.evidence.response}
              </pre>
            </div>
          </div>
        </div>

        {/* Right Col: Metadata & References */}
        <div className="space-y-6">
          <div className="p-5 rounded-xl card-bg border app-border shadow-sm space-y-4">
            <h2 className="text-xs font-semibold text-app-dim uppercase tracking-wider font-mono">
              Metadata & Attributes
            </h2>

            <dl className="space-y-3 text-xs">
              <div>
                <dt className="text-app-dim font-mono text-[11px]">Finding UUID</dt>
                <dd className="font-mono text-app-main mt-0.5">{finding.id}</dd>
              </div>
              <div>
                <dt className="text-app-dim font-mono text-[11px]">Scan Origin</dt>
                <dd className="font-mono text-app-main mt-0.5">{finding.scanId}</dd>
              </div>
              <div>
                <dt className="text-app-dim font-mono text-[11px]">Common Weakness Enumeration</dt>
                <dd className="text-app-main mt-0.5 font-medium">{finding.cwe}</dd>
              </div>
              <div>
                <dt className="text-app-dim font-mono text-[11px]">CVSS v3.1 Score</dt>
                <dd className="text-app-main mt-0.5 font-bold font-mono">{finding.cvss.toFixed(1)} / 10.0</dd>
              </div>
              <div>
                <dt className="text-app-dim font-mono text-[11px]">Category</dt>
                <dd className="text-app-main mt-0.5 font-medium">{finding.category}</dd>
              </div>
            </dl>
          </div>

          <div className="p-5 rounded-xl card-bg border app-border shadow-sm space-y-3">
            <h2 className="text-xs font-semibold text-app-dim uppercase tracking-wider font-mono">
              External References
            </h2>
            <ul className="space-y-2 text-xs">
              <li>
                <a
                  href={`https://cwe.mitre.org/data/definitions/${finding.cwe.replace('CWE-', '')}.html`}
                  target="_blank"
                  rel="noreferrer"
                  className="text-emerald-600 dark:text-emerald-400 hover:underline flex items-center gap-1.5"
                >
                  MITRE CWE Definition <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </li>
              <li>
                <a
                  href="https://owasp.org/www-project-top-ten/"
                  target="_blank"
                  rel="noreferrer"
                  className="text-emerald-600 dark:text-emerald-400 hover:underline flex items-center gap-1.5"
                >
                  OWASP Top 10 Guidelines <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};
