import React, { useEffect, useState } from 'react';
import {
  Target as TargetIcon,
  Plus,
  Trash2,
  Edit2,
  Globe,
  Server,
  ExternalLink,
  X,
  AlertTriangle,
  Lock,
  KeyRound
} from 'lucide-react';
import { api } from '../services/api';
import { Target } from '../types';
import { LoadingState, ErrorState, EmptyState } from '../components/CommonUI';

export const Targets: React.FC = () => {
  const [targets, setTargets] = useState<Target[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Modal State
  const [modalOpen, setModalOpen] = useState(false);
  const [editingTarget, setEditingTarget] = useState<Target | null>(null);
  const [name, setName] = useState('');
  const [url, setUrl] = useState('');
  const [environment, setEnvironment] = useState<Target['environment']>('PRODUCTION');
  const [scopeType, setScopeType] = useState<Target['scopeType']>('WEB_APP');
  const [criticality, setCriticality] = useState<Target['criticality']>('HIGH');
  const [requiresAuth, setRequiresAuth] = useState(false);
  const [authUsername, setAuthUsername] = useState('');
  const [authPassword, setAuthPassword] = useState('');

  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadTargets = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getTargets();
      setTargets(data);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch authorized security targets.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTargets();
  }, []);

  const openCreateModal = () => {
    setEditingTarget(null);
    setName('');
    setUrl('');
    setEnvironment('PRODUCTION');
    setScopeType('WEB_APP');
    setCriticality('HIGH');
    setRequiresAuth(false);
    setAuthUsername('');
    setAuthPassword('');
    setFormError(null);
    setModalOpen(true);
  };

  const openEditModal = (t: Target) => {
    setEditingTarget(t);
    setName(t.name);
    setUrl(t.url);
    setEnvironment(t.environment);
    setScopeType(t.scopeType);
    setCriticality(t.criticality);
    setRequiresAuth(!!t.requiresAuth);
    setAuthUsername(t.authUsername || '');
    setAuthPassword(t.authPassword || '');
    setFormError(null);
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);

    // Form validation
    if (!name.trim()) {
      setFormError('Target Name is required.');
      return;
    }
    if (!url.trim() || (!url.startsWith('http://') && !url.startsWith('https://'))) {
      setFormError('Please enter a valid HTTP or HTTPS target URI.');
      return;
    }
    if (requiresAuth && (!authUsername.trim() || !authPassword.trim())) {
      setFormError('Authenticated scan requires both scanner username and password/token.');
      return;
    }

    setSubmitting(true);
    try {
      if (editingTarget) {
        const updated = await api.updateTarget(editingTarget.id, {
          name,
          url,
          environment,
          scopeType,
          criticality,
          requiresAuth,
          authUsername: requiresAuth ? authUsername : undefined,
          authPassword: requiresAuth ? authPassword : undefined,
        });
        setTargets((prev) => prev.map((t) => (t.id === updated.id ? updated : t)));
      } else {
        const created = await api.createTarget({
          name,
          url,
          environment,
          scopeType,
          criticality,
          requiresAuth,
          authUsername: requiresAuth ? authUsername : undefined,
          authPassword: requiresAuth ? authPassword : undefined,
        });
        setTargets((prev) => [created, ...prev]);
      }
      setModalOpen(false);
    } catch (err: any) {
      setFormError(err.message || 'Error occurred while saving target.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm('Are you sure you want to delete this target from security perimeter monitoring?')) return;
    try {
      await api.deleteTarget(id);
      setTargets((prev) => prev.filter((t) => t.id !== id));
    } catch (err: any) {
      alert(`Deletion failed: ${err.message}`);
    }
  };

  if (loading) return <LoadingState message="Enumerating authorized attack surface targets..." />;
  if (error) return <ErrorState message={error} onRetry={loadTargets} />;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-app-main flex items-center gap-2">
            <TargetIcon className="w-6 h-6 text-emerald-500 dark:text-emerald-400" /> Monitored Scope & Targets
          </h1>
          <p className="text-xs text-app-muted mt-0.5">
            Authorized web applications, microservices, and external ingress APIs permitted for dynamic analysis
          </p>
        </div>
        <button
          onClick={openCreateModal}
          className="px-3.5 py-2 bg-emerald-500 hover:bg-emerald-400 text-slate-950 rounded-lg text-xs font-semibold flex items-center gap-1.5 shadow-sm transition cursor-pointer"
        >
          <Plus className="w-4 h-4" /> Add Security Target
        </button>
      </div>

      {/* Target Cards Grid */}
      {targets.length === 0 ? (
        <EmptyState
          title="No Targets Configured"
          description="Register your first domain or API endpoint to launch vulnerability scans."
          action={
            <button
              onClick={openCreateModal}
              className="px-3.5 py-2 bg-emerald-500 text-slate-950 font-semibold text-xs rounded-lg hover:bg-emerald-400 cursor-pointer"
            >
              Add Target
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {targets.map((target) => (
            <div
              key={target.id}
              className="p-5 rounded-xl card-bg border app-border shadow-sm hover:border-emerald-500/50 transition flex flex-col justify-between"
            >
              <div>
                <div className="flex items-start justify-between gap-2 mb-2">
                  <div className="flex items-center gap-2">
                    <span className="p-2 rounded-lg subtle-bg text-emerald-500 dark:text-emerald-400 border app-border">
                      {target.scopeType === 'API' ? <Server className="w-4 h-4" /> : <Globe className="w-4 h-4" />}
                    </span>
                    <div>
                      <h3 className="font-semibold text-sm text-app-main">{target.name}</h3>
                      <span className="text-[10px] font-mono text-app-dim">{target.id}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    {target.requiresAuth && (
                      <span
                        title="Authenticated scan credentials configured"
                        className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/30 flex items-center gap-1"
                      >
                        <Lock className="w-3 h-3" /> Auth
                      </span>
                    )}
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${
                        target.criticality === 'CRITICAL'
                          ? 'bg-red-500/10 text-red-600 dark:text-red-400 border-red-500/30'
                          : target.criticality === 'HIGH'
                          ? 'bg-orange-500/10 text-orange-600 dark:text-orange-400 border-orange-500/30'
                          : target.criticality === 'MEDIUM'
                          ? 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30'
                          : 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/30'
                      }`}
                    >
                      {target.criticality}
                    </span>
                  </div>
                </div>

                <a
                  href={target.url}
                  target="_blank"
                  rel="noreferrer"
                  className="font-mono text-xs text-app-muted hover:text-emerald-500 dark:hover:text-emerald-400 flex items-center gap-1 truncate mb-4"
                >
                  {target.url} <ExternalLink className="w-3 h-3 shrink-0" />
                </a>

                <div className="grid grid-cols-2 gap-2 text-xs mb-4">
                  <div className="p-2 rounded subtle-bg border app-border">
                    <span className="text-[10px] text-app-dim block uppercase font-mono">Environment</span>
                    <span className="text-app-main font-medium">{target.environment}</span>
                  </div>
                  <div className="p-2 rounded subtle-bg border app-border">
                    <span className="text-[10px] text-app-dim block uppercase font-mono">Open Vulns</span>
                    <span className="text-emerald-600 dark:text-emerald-400 font-bold font-mono">{target.totalVulnerabilities}</span>
                  </div>
                </div>
              </div>

              <div className="pt-3 border-t app-border flex items-center justify-between text-xs text-app-muted">
                <span className="text-[11px] font-mono text-app-dim">
                  Scanned: {target.lastScannedAt ? new Date(target.lastScannedAt).toLocaleDateString() : 'Never'}
                </span>
                <div className="flex items-center gap-1">
                  <button
                    onClick={() => openEditModal(target)}
                    className="p-1.5 text-app-muted hover:text-app-main hover:bg-slate-100 dark:hover:bg-slate-800 rounded transition cursor-pointer"
                    title="Edit target"
                  >
                    <Edit2 className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => handleDelete(target.id)}
                    className="p-1.5 text-app-muted hover:text-rose-500 hover:bg-slate-100 dark:hover:bg-slate-800 rounded transition cursor-pointer"
                    title="Delete target"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Target Create / Edit Modal with Authenticated Scan Toggle */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg card-bg border app-border rounded-2xl shadow-2xl p-6 relative max-h-[90vh] overflow-y-auto">
            <button
              onClick={() => setModalOpen(false)}
              className="absolute top-5 right-5 text-app-muted hover:text-app-main p-1 cursor-pointer"
            >
              <X className="w-5 h-5" />
            </button>

            <h2 className="text-lg font-bold text-app-main mb-1">
              {editingTarget ? 'Edit Monitored Target' : 'Register Target Scope'}
            </h2>
            <p className="text-xs text-app-muted mb-5">
              Specify network endpoints and categorization under legal rules of engagement.
            </p>

            {formError && (
              <div className="mb-4 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-600 dark:text-red-400 text-xs flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{formError}</span>
              </div>
            )}

            <form onSubmit={handleSave} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-app-main mb-1">Target Name</label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g., Billing Microservice v2"
                  className="w-full input-bg border app-border rounded-lg px-3 py-2 text-xs text-app-main placeholder-slate-400 focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
                  required
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-app-main mb-1">Base Target URL</label>
                <input
                  type="url"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder="https://api.internal.bank.net"
                  className="w-full input-bg border app-border rounded-lg px-3 py-2 text-xs text-app-main placeholder-slate-400 focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
                  required
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-medium text-app-main mb-1">Environment</label>
                  <select
                    value={environment}
                    onChange={(e) => setEnvironment(e.target.value as Target['environment'])}
                    className="w-full input-bg border app-border rounded-lg px-2.5 py-2 text-xs text-app-main focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
                  >
                    <option value="PRODUCTION">Production</option>
                    <option value="STAGING">Staging</option>
                    <option value="DEVELOPMENT">Development</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-medium text-app-main mb-1">Scope Type</label>
                  <select
                    value={scopeType}
                    onChange={(e) => setScopeType(e.target.value as Target['scopeType'])}
                    className="w-full input-bg border app-border rounded-lg px-2.5 py-2 text-xs text-app-main focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
                  >
                    <option value="WEB_APP">Web App</option>
                    <option value="API">API Gateway</option>
                    <option value="MICROSERVICE">Microservice</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-medium text-app-main mb-1">Asset Tier</label>
                  <select
                    value={criticality}
                    onChange={(e) => setCriticality(e.target.value as Target['criticality'])}
                    className="w-full input-bg border app-border rounded-lg px-2.5 py-2 text-xs text-app-main focus:outline-none focus:ring-1 focus:ring-emerald-500 focus:border-emerald-500"
                  >
                    <option value="CRITICAL">Tier 1 - Critical</option>
                    <option value="HIGH">Tier 2 - High</option>
                    <option value="MEDIUM">Tier 3 - Medium</option>
                    <option value="LOW">Tier 4 - Low</option>
                  </select>
                </div>
              </div>

              {/* Authenticated Scan Toggle */}
              <div className="p-3.5 rounded-xl subtle-bg border app-border space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <KeyRound className="w-4 h-4 text-purple-500 dark:text-purple-400" />
                    <div>
                      <span className="text-xs font-medium text-app-main block">Authenticated Scan</span>
                      <span className="text-[10px] text-app-dim">
                        Enable automated crawler authentication to test post-login endpoints
                      </span>
                    </div>
                  </div>
                  <input
                    type="checkbox"
                    id="auth-toggle"
                    checked={requiresAuth}
                    onChange={(e) => setRequiresAuth(e.target.checked)}
                    className="accent-purple-500 h-4 w-4 cursor-pointer"
                  />
                </div>

                {requiresAuth && (
                  <div className="pt-2 border-t app-border grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-[11px] font-mono text-app-dim uppercase mb-1">
                        Scanner Username / Email
                      </label>
                      <input
                        type="text"
                        value={authUsername}
                        onChange={(e) => setAuthUsername(e.target.value)}
                        placeholder="test_sec_crawler@corp.net"
                        className="w-full input-bg border app-border rounded-lg px-3 py-1.5 text-xs text-app-main placeholder-slate-400 focus:outline-none focus:border-purple-500"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-mono text-app-dim uppercase mb-1">
                        Scanner Password / Bearer Token
                      </label>
                      <input
                        type="password"
                        value={authPassword}
                        onChange={(e) => setAuthPassword(e.target.value)}
                        placeholder="••••••••••••"
                        className="w-full input-bg border app-border rounded-lg px-3 py-1.5 text-xs text-app-main placeholder-slate-400 focus:outline-none focus:border-purple-500"
                      />
                    </div>
                  </div>
                )}
              </div>

              <div className="pt-4 flex items-center justify-end gap-2 border-t app-border">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-3.5 py-2 rounded-lg card-bg hover:bg-slate-100 dark:hover:bg-slate-800 text-app-muted text-xs font-medium transition cursor-pointer border app-border"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-semibold transition cursor-pointer disabled:opacity-50"
                >
                  {submitting ? 'Saving...' : editingTarget ? 'Update Target' : 'Register Target'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
