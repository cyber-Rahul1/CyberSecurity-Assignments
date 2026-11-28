import React, { useEffect, useState } from 'react';
import {
  FileText,
  Download,
  Plus,
  CheckCircle2,
  Moon,
  Sun,
  Key,
  User,
  ShieldCheck,
  AlertCircle
} from 'lucide-react';
import { api } from '../services/api';
import { SecurityReport, Target } from '../types';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { LoadingState, ErrorState } from '../components/CommonUI';

export const Reports: React.FC = () => {
  const [reports, setReports] = useState<SecurityReport[]>([]);
  const [targets, setTargets] = useState<Target[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // New report generation state
  const [selectedTargetId, setSelectedTargetId] = useState('');
  const [format, setFormat] = useState<SecurityReport['format']>('PDF');
  const [generating, setGenerating] = useState(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [rList, tList] = await Promise.all([api.getReports(), api.getTargets()]);
      setReports(rList);
      setTargets(tList);
      if (tList.length > 0) setSelectedTargetId(tList[0].id);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch executive compliance reports.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    setSuccessMsg(null);
    try {
      const rep = await api.generateReport(selectedTargetId, format);
      setReports((prev) => [rep, ...prev]);
      setSuccessMsg(`Report generated successfully: ${rep.title}`);
      setTimeout(() => setSuccessMsg(null), 4000);
    } catch (err: any) {
      alert(`Report compilation failed: ${err.message}`);
    } finally {
      setGenerating(false);
    }
  };

  const handleDownloadStub = (report: SecurityReport) => {
    const dummyContent = JSON.stringify(
      {
        reportId: report.id,
        title: report.title,
        target: report.targetName,
        exportDate: report.generatedAt,
        format: report.format,
        status: 'OFFICIAL_COMPLIANCE_SIGN_OFF',
        confidentiality: 'HIGHLY_CONFIDENTIAL',
      },
      null,
      2
    );
    const blob = new Blob([dummyContent], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${report.title.toLowerCase().replace(/[^a-z0-9]/g, '_')}.${report.format.toLowerCase()}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <LoadingState message="Assembling executive compliance reporting repository..." />;
  if (error) return <ErrorState message={error} onRetry={loadData} />;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
          <FileText className="w-6 h-6 text-emerald-400" /> Executive Reports & Compliance Exports
        </h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Download audit-ready executive summaries, board briefings, and technical vulnerability feeds
        </p>
      </div>

      {successMsg && (
        <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-400 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Generator card */}
      <div className="p-5 rounded-xl bg-[#0d1424] border border-slate-800">
        <h2 className="text-sm font-semibold text-white mb-1">Generate On-Demand Compliance Report</h2>
        <p className="text-xs text-slate-400 mb-4">
          Compile automated findings into signed executive PDF or developer-friendly JSON/CSV exports.
        </p>

        <form onSubmit={handleGenerate} className="flex flex-col sm:flex-row items-end gap-3">
          <div className="w-full sm:flex-1">
            <label className="block text-[11px] font-mono text-slate-400 uppercase mb-1">Target</label>
            <select
              value={selectedTargetId}
              onChange={(e) => setSelectedTargetId(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
            >
              {targets.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </select>
          </div>

          <div className="w-full sm:w-44">
            <label className="block text-[11px] font-mono text-slate-400 uppercase mb-1">Format</label>
            <select
              value={format}
              onChange={(e) => setFormat(e.target.value as SecurityReport['format'])}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
            >
              <option value="PDF">Executive PDF (.pdf)</option>
              <option value="CSV">Findings Spreadsheet (.csv)</option>
              <option value="JSON">SIEM Ingestion Stream (.json)</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={generating}
            className="w-full sm:w-auto px-4 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-xs rounded-lg transition disabled:opacity-50 flex items-center justify-center gap-1.5 shrink-0 cursor-pointer"
          >
            {generating ? 'Compiling...' : 'Generate Report'}
          </button>
        </form>
      </div>

      {/* Reports listing */}
      <div className="rounded-xl bg-[#0d1424] border border-slate-800 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-900/60 border-b border-slate-800 text-slate-400 font-mono uppercase text-[10px]">
              <tr>
                <th className="py-3 px-4">Report Title</th>
                <th className="py-3 px-4">Associated Target</th>
                <th className="py-3 px-4">Format</th>
                <th className="py-3 px-4">Size</th>
                <th className="py-3 px-4">Generated Date</th>
                <th className="py-3 px-4 text-right">Download</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-sans">
              {reports.map((rep) => (
                <tr key={rep.id} className="hover:bg-slate-800/25 transition">
                  <td className="py-3.5 px-4">
                    <span className="font-medium text-white block">{rep.title}</span>
                    <span className="text-[10px] font-mono text-slate-500">{rep.id}</span>
                  </td>
                  <td className="py-3.5 px-4 font-medium text-slate-300">{rep.targetName}</td>
                  <td className="py-3.5 px-4">
                    <span className="px-2 py-0.5 rounded bg-slate-800 text-emerald-400 font-mono text-[11px] font-bold border border-slate-700">
                      {rep.format}
                    </span>
                  </td>
                  <td className="py-3.5 px-4 font-mono text-slate-400">
                    {(rep.sizeBytes / 1024 / 1024).toFixed(2)} MB
                  </td>
                  <td className="py-3.5 px-4 font-mono text-slate-400">
                    {new Date(rep.generatedAt).toLocaleDateString([], {
                      month: 'short',
                      day: 'numeric',
                      year: 'numeric',
                    })}
                  </td>
                  <td className="py-3.5 px-4 text-right">
                    <button
                      onClick={() => handleDownloadStub(rep)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium border border-slate-700 transition cursor-pointer"
                    >
                      <Download className="w-3.5 h-3.5 text-emerald-400" /> Download
                    </button>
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

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [apiKey, setApiKey] = useState('apex_live_sec_99182301928491028471029');
  const [showKey, setShowKey] = useState(false);
  const [savedNote, setSavedNote] = useState<string | null>(null);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    setSavedNote('SecOps preferences and API keys updated successfully.');
    setTimeout(() => setSavedNote(null), 3000);
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">Platform Settings & Security Profile</h1>
        <p className="text-xs text-slate-400 mt-0.5">
          Configure authentication tokens, scanning cadence, theme persistence, and API integration
        </p>
      </div>

      {savedNote && (
        <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-400 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          <span>{savedNote}</span>
        </div>
      )}

      {/* Profile Card */}
      <div className="p-6 rounded-xl bg-[#0d1424] border border-slate-800 space-y-4">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          <User className="w-4 h-4 text-emerald-400" /> Analyst Identity & Session
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <div>
            <label className="block text-slate-500 font-mono text-[11px] mb-1">Full Name</label>
            <input
              type="text"
              readOnly
              value={user?.name || 'Alex Rivera'}
              className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-slate-300 font-medium cursor-not-allowed"
            />
          </div>
          <div>
            <label className="block text-slate-500 font-mono text-[11px] mb-1">Email Account</label>
            <input
              type="email"
              readOnly
              value={user?.email || 'alex.rivera@apexsec.corp'}
              className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-slate-300 font-medium cursor-not-allowed"
            />
          </div>
          <div>
            <label className="block text-slate-500 font-mono text-[11px] mb-1">Security Role</label>
            <input
              type="text"
              readOnly
              value={user?.role || 'SECURITY_LEAD'}
              className="w-full bg-slate-900 border border-slate-800 rounded-lg px-3 py-2 text-emerald-400 font-mono font-bold cursor-not-allowed"
            />
          </div>
        </div>
      </div>

      {/* Theme Card */}
      <div className="p-6 rounded-xl bg-[#0d1424] border border-slate-800 space-y-4">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          {theme === 'dark' ? <Moon className="w-4 h-4 text-purple-400" /> : <Sun className="w-4 h-4 text-amber-400" />}
          Display & Appearance
        </h2>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs font-medium text-slate-200">Current Theme: {theme === 'dark' ? 'Dark Mode' : 'Light Mode'}</p>
            <p className="text-[11px] text-slate-500">Theme selection persists across reloads via local browser storage.</p>
          </div>
          <button
            onClick={toggleTheme}
            className="px-3.5 py-2 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-lg text-xs font-medium border border-slate-700 transition cursor-pointer"
          >
            Toggle to {theme === 'dark' ? 'Light' : 'Dark'} Mode
          </button>
        </div>
      </div>

      {/* API Key Token Card */}
      <div className="p-6 rounded-xl bg-[#0d1424] border border-slate-800 space-y-4">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          <Key className="w-4 h-4 text-amber-400" /> API Access Token & CI/CD Webhooks
        </h2>
        <form onSubmit={handleSave} className="space-y-3">
          <div>
            <label className="block text-slate-500 font-mono text-[11px] mb-1">Scanner Engine Secret Token</label>
            <div className="flex items-center gap-2">
              <input
                type={showKey ? 'text' : 'password'}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-100 font-mono focus:outline-none focus:border-emerald-500"
              />
              <button
                type="button"
                onClick={() => setShowKey(!showKey)}
                className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs border border-slate-700 transition cursor-pointer"
              >
                {showKey ? 'Hide' : 'Reveal'}
              </button>
            </div>
          </div>
          <div className="pt-2 flex justify-end">
            <button
              type="submit"
              className="px-4 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold text-xs rounded-lg transition cursor-pointer"
            >
              Update API Keys
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
