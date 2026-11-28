import React from 'react';
import { Severity, FindingStatus } from '../types';

export const SeverityBadge: React.FC<{ severity: Severity }> = ({ severity }) => {
  const styles: Record<Severity, string> = {
    CRITICAL: 'bg-red-500/15 text-red-400 border-red-500/30',
    HIGH: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
    MEDIUM: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
    LOW: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
    INFO: 'bg-slate-500/15 text-slate-400 border-slate-500/30',
  };

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold tracking-wide border ${styles[severity] || styles.INFO}`}>
      {severity}
    </span>
  );
};

export const StatusBadge: React.FC<{ status: FindingStatus }> = ({ status }) => {
  const styles: Record<FindingStatus, string> = {
    OPEN: 'bg-rose-500/10 text-rose-300 border-rose-500/20',
    CONFIRMED: 'bg-purple-500/10 text-purple-300 border-purple-500/20',
    IN_PROGRESS: 'bg-sky-500/10 text-sky-300 border-sky-500/20',
    RESOLVED: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/20',
    FALSE_POSITIVE: 'bg-zinc-500/10 text-zinc-400 border-zinc-500/20',
  };

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${styles[status]}`}>
      {status.replace('_', ' ')}
    </span>
  );
};

export const LoadingState: React.FC<{ message?: string }> = ({ message = 'Loading security data...' }) => (
  <div className="flex flex-col items-center justify-center p-12 text-center text-slate-400">
    <div className="w-8 h-8 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mb-4" />
    <p className="text-sm tracking-wide font-medium">{message}</p>
  </div>
);

export const EmptyState: React.FC<{ title: string; description: string; action?: React.ReactNode }> = ({
  title,
  description,
  action,
}) => (
  <div className="flex flex-col items-center justify-center p-12 text-center border border-dashed border-slate-800 rounded-xl bg-slate-900/30 my-4">
    <div className="w-12 h-12 rounded-full bg-slate-800/80 flex items-center justify-center text-slate-400 mb-3">
      <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4" />
      </svg>
    </div>
    <h3 className="text-base font-semibold text-slate-200 mb-1">{title}</h3>
    <p className="text-sm text-slate-400 max-w-sm mb-4">{description}</p>
    {action}
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div className="p-6 rounded-xl bg-red-950/20 border border-red-500/30 text-red-300 my-4">
    <div className="flex items-start gap-3">
      <div className="w-6 h-6 rounded-full bg-red-500/20 flex items-center justify-center text-red-400 shrink-0 mt-0.5">
        !
      </div>
      <div className="flex-1">
        <h4 className="text-sm font-semibold text-red-200">Security API Error</h4>
        <p className="text-xs text-red-300/80 mt-1 font-mono">{message}</p>
        {onRetry && (
          <button
            onClick={onRetry}
            className="mt-3 px-3 py-1.5 bg-red-500/20 hover:bg-red-500/30 border border-red-500/40 text-red-200 rounded text-xs font-medium transition cursor-pointer"
          >
            Retry Request
          </button>
        )}
      </div>
    </div>
  </div>
);
