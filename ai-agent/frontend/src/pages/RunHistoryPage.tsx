import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { fetchAgentRuns } from '../services/api';
import { History, CheckCircle2, XCircle, Clock } from 'lucide-react';

export const RunHistoryPage: React.FC = () => {
  const runsQuery = useQuery({ queryKey: ['agentRuns'], queryFn: fetchAgentRuns, refetchInterval: 3000 });
  const runs = runsQuery.data || [];

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Run History</h1>
        <p className="text-slate-400 text-sm mt-1">
          Historical log of all asynchronous ReAct agent runs initiated during this application session.
        </p>
      </div>

      <div className="p-6 rounded-xl bg-[#0E131F] border border-[#1F293D]">
        {runs.length === 0 ? (
          <div className="text-center py-8 text-xs text-slate-500">
            No agent runs launched in this session. Trigger one from the Lab Console.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#1F293D] text-slate-400 uppercase tracking-wider">
                  <th className="pb-3 font-semibold">Run ID</th>
                  <th className="pb-3 font-semibold">Challenge</th>
                  <th className="pb-3 font-semibold">Status</th>
                  <th className="pb-3 font-semibold">Verification</th>
                  <th className="pb-3 font-semibold">Steps</th>
                  <th className="pb-3 font-semibold">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1F293D]">
                {runs.map((r) => (
                  <tr key={r.run_id} className="hover:bg-[#141B2D]/50 transition-colors">
                    <td className="py-3 font-mono text-cyan-400">{r.run_id.substring(0, 8)}</td>
                    <td className="py-3 font-medium text-slate-200">{r.challenge_name}</td>
                    <td className="py-3">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-semibold uppercase ${
                        r.status === 'completed' ? 'text-emerald-400 bg-emerald-500/10' : 'text-cyan-400 bg-cyan-500/10'
                      }`}>
                        {r.status}
                      </span>
                    </td>
                    <td className="py-3">
                      {r.webhook_verified ? (
                        <span className="text-emerald-400 flex items-center space-x-1">
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>HMAC Verified</span>
                        </span>
                      ) : (
                        <span className="text-slate-400">-</span>
                      )}
                    </td>
                    <td className="py-3 text-slate-400">{r.step_count} tool calls</td>
                    <td className="py-3 font-mono text-slate-400">{r.created_at}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
