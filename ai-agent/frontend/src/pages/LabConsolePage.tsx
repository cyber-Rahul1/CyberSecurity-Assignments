import React, { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { fetchChallenges, triggerAgentRun, fetchAgentRunById } from '../services/api';
import { FlaskConical, Play, CheckCircle2, Clock, AlertCircle, ShieldAlert } from 'lucide-react';

export const LabConsolePage: React.FC = () => {
  const challengesQuery = useQuery({ queryKey: ['challenges'], queryFn: fetchChallenges });
  const [selectedKey, setSelectedKey] = useState<string>('errorHandlingChallenge');
  const [activeRunId, setActiveRunId] = useState<string | null>(null);

  const runQuery = useQuery({
    queryKey: ['activeRun', activeRunId],
    queryFn: () => (activeRunId ? fetchAgentRunById(activeRunId) : null),
    enabled: Boolean(activeRunId),
    refetchInterval: (query) => (query.state.data?.status === 'completed' || query.state.data?.status === 'failed' ? false : 1500),
  });

  const runMutation = useMutation({
    mutationFn: triggerAgentRun,
    onSuccess: (data) => {
      setActiveRunId(data.run_id);
    },
  });

  const challenges = challengesQuery.data || [];
  const run = runQuery.data;

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Isolated Lab Console</h1>
        <p className="text-slate-400 text-sm mt-1">
          Authorized execution against isolated OWASP Juice Shop challenges with HMAC webhook verification.
        </p>
      </div>

      {/* Lab Safety Warning Banner */}
      <div className="p-4 rounded-xl bg-cyan-950/20 border border-cyan-500/30 flex items-center space-x-3 text-xs text-cyan-200">
        <ShieldAlert className="w-5 h-5 text-cyan-400 flex-shrink-0" />
        <div>
          <strong className="text-white">Strict Isolation Enforced:</strong> All executions run in disposable SQLite workspaces. External network access is blocked, and operations are constrained to authorized training challenges.
        </div>
      </div>

      {/* Challenge Selection & Trigger */}
      <div className="p-6 rounded-xl bg-[#0E131F] border border-[#1F293D] space-y-4">
        <h2 className="text-sm font-semibold text-white uppercase tracking-wider">Select Authorized Training Challenge</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {challenges.map((c) => (
            <div
              key={c.key}
              onClick={() => setSelectedKey(c.key)}
              className={`p-4 rounded-lg border cursor-pointer transition-all ${
                selectedKey === c.key
                  ? 'bg-cyan-500/10 border-cyan-500/50 text-white'
                  : 'bg-[#141B2D] border-[#1F293D] text-slate-400 hover:text-white'
              }`}
            >
              <div className="font-semibold text-sm text-slate-100">{c.name}</div>
              <div className="text-xs text-slate-400 mt-1">{c.category} • Diff {c.difficulty}</div>
              <p className="text-[11px] text-slate-400 mt-2 line-clamp-2">{c.description}</p>
            </div>
          ))}
        </div>

        <div className="pt-2">
          <button
            onClick={() => runMutation.mutate(selectedKey)}
            disabled={runMutation.isPending || run?.status === 'running'}
            className="px-6 py-2.5 rounded-lg bg-cyan-500 text-slate-950 font-bold text-sm hover:bg-cyan-400 disabled:opacity-50 flex items-center space-x-2"
          >
            <Play className="w-4 h-4 fill-current" />
            <span>{run?.status === 'running' ? 'Executing Trajectory...' : 'Launch Agent Trajectory'}</span>
          </button>
        </div>
      </div>

      {/* Live Run Monitor */}
      {run && (
        <div className="p-6 rounded-xl bg-[#0E131F] border border-[#1F293D] space-y-4">
          <div className="flex items-center justify-between border-b border-[#1F293D] pb-4">
            <div>
              <div className="text-xs text-slate-400 uppercase font-mono">Run ID: {run.run_id}</div>
              <div className="text-lg font-bold text-white mt-0.5">{run.challenge_name}</div>
            </div>
            <div>
              <span
                className={`px-3 py-1 rounded-full text-xs font-semibold uppercase tracking-wider ${
                  run.status === 'completed'
                    ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                    : run.status === 'failed'
                    ? 'bg-red-500/20 text-red-400 border border-red-500/30'
                    : 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 animate-pulse'
                }`}
              >
                {run.status}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
            <div className="p-3 bg-[#141B2D] rounded border border-[#1F293D]">
              <span className="text-slate-400">Initial State:</span>
              <div className="text-white font-mono mt-1">{run.before_solved ? 'Solved' : 'Unsolved (Clean)'}</div>
            </div>
            <div className="p-3 bg-[#141B2D] rounded border border-[#1F293D]">
              <span className="text-slate-400">Final State:</span>
              <div className="text-white font-mono mt-1">{run.after_solved ? 'Solved' : 'Incomplete'}</div>
            </div>
            <div className="p-3 bg-[#141B2D] rounded border border-[#1F293D]">
              <span className="text-slate-400">Executed Steps:</span>
              <div className="text-white font-mono mt-1">{run.step_count} tool calls</div>
            </div>
            <div className="p-3 bg-[#141B2D] rounded border border-[#1F293D]">
              <span className="text-slate-400">HMAC Webhook:</span>
              <div className="text-emerald-400 font-mono mt-1 font-semibold">
                {run.webhook_verified ? 'Verified Accepted' : 'Pending...'}
              </div>
            </div>
          </div>

          {/* Tool Calls Stream */}
          <div>
            <h3 className="text-xs font-semibold text-slate-400 uppercase mb-2">Executed Tool Sequence</h3>
            <div className="space-y-2">
              {run.tool_calls.map((tc, idx) => (
                <div key={idx} className="p-3 bg-[#141B2D] rounded border border-[#1F293D] text-xs font-mono">
                  <span className="text-cyan-400">{tc[0]}</span>
                  <span className="text-slate-400 ml-2">{JSON.stringify(tc[1])}</span>
                </div>
              ))}
            </div>
          </div>

          {run.final_response && (
            <div className="p-4 bg-[#141B2D] rounded border border-[#1F293D] text-xs text-slate-200">
              <strong className="text-slate-400 block mb-1">Agent Final Response:</strong>
              {run.final_response}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
