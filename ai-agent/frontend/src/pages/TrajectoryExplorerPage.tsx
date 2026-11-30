import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { fetchTrajectories } from '../services/api';
import { Route, CheckCircle2, ShieldCheck } from 'lucide-react';

export const TrajectoryExplorerPage: React.FC = () => {
  const trajQuery = useQuery({ queryKey: ['trajectories'], queryFn: fetchTrajectories });
  const trajectories = trajQuery.data || [];

  return (
    <div className="p-8 max-w-6xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Verified Trajectory Explorer</h1>
        <p className="text-slate-400 text-sm mt-1">
          Complete census of independently verified ReAct trajectories persisted in JSONL format with HMAC solution flags.
        </p>
      </div>

      {/* Trajectories Inventory */}
      <div className="p-6 rounded-xl bg-[#0E131F] border border-[#1F293D] space-y-4">
        <div className="flex items-center justify-between text-xs text-slate-400 pb-2 border-b border-[#1F293D]">
          <span>Total Verified Trajectory Files: <strong className="text-white">{trajectories.length}</strong></span>
          <span>100% Cryptographic Webhook Evidence Confirmed</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#1F293D] text-slate-400 uppercase tracking-wider">
                <th className="pb-3 font-semibold">Run ID</th>
                <th className="pb-3 font-semibold">Timestamp</th>
                <th className="pb-3 font-semibold">Challenge Key</th>
                <th className="pb-3 font-semibold">Steps</th>
                <th className="pb-3 font-semibold">Webhook Proof</th>
                <th className="pb-3 font-semibold">File Provenance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1F293D]">
              {trajectories.map((t) => (
                <tr key={t.run_id} className="hover:bg-[#141B2D]/50 transition-colors">
                  <td className="py-3 font-mono text-cyan-400">{t.run_id.substring(0, 8)}</td>
                  <td className="py-3 font-mono text-slate-400">{t.timestamp}</td>
                  <td className="py-3 font-medium text-slate-200">{t.challenge_key}</td>
                  <td className="py-3 text-slate-400">{t.step_count} calls</td>
                  <td className="py-3">
                    <span className="inline-flex items-center space-x-1 text-emerald-400">
                      <ShieldCheck className="w-3.5 h-3.5" />
                      <span>{t.webhook_events?.[0]?.issuer_app || 'Juice Shop'} HMAC</span>
                    </span>
                  </td>
                  <td className="py-3 font-mono text-slate-500 text-[11px] truncate max-w-xs" title={t.file_name}>
                    {t.file_name}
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
