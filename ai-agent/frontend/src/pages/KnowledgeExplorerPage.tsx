import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { queryKnowledge } from '../services/api';
import { BookOpen, Search, CheckCircle2, XCircle, Clock } from 'lucide-react';

export const KnowledgeExplorerPage: React.FC = () => {
  const [query, setQuery] = useState('Where is the score board challenge on Juice Shop?');
  const [activeQuery, setActiveQuery] = useState('Where is the score board challenge on Juice Shop?');

  const knowledgeQuery = useQuery({
    queryKey: ['knowledge', activeQuery],
    queryFn: () => queryKnowledge(activeQuery),
    enabled: Boolean(activeQuery),
  });

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) setActiveQuery(query.trim());
  };

  const data = knowledgeQuery.data;

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">RAG Knowledge Explorer</h1>
        <p className="text-slate-400 text-sm mt-1">
          Query the in-memory BM25 retrieval pipeline with security intent gating and score filtering.
        </p>
      </div>

      {/* Query Search Bar */}
      <form onSubmit={handleSearch} className="flex space-x-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search security references (e.g. 'AS-REP roasting', 'Nmap port scan', 'Juice shop score board')..."
            className="w-full bg-[#0E131F] border border-[#1F293D] rounded-lg pl-10 pr-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500/50"
          />
        </div>
        <button
          type="submit"
          className="px-5 py-2.5 rounded-lg bg-cyan-500 text-slate-950 font-semibold text-sm hover:bg-cyan-400"
        >
          Query RAG
        </button>
      </form>

      {/* Intent & Latency Banner */}
      {data && (
        <div className="p-5 rounded-xl bg-[#0E131F] border border-[#1F293D] flex items-center justify-between text-xs">
          <div className="flex items-center space-x-6">
            <div>
              <span className="text-slate-400">Security Intent Gating:</span>
              <div className="mt-1 flex items-center space-x-1.5">
                {data.is_security_intent ? (
                  <span className="inline-flex items-center text-emerald-400 font-semibold">
                    <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
                    Passed (Intent: {data.detected_category})
                  </span>
                ) : (
                  <span className="inline-flex items-center text-amber-400 font-semibold">
                    <XCircle className="w-3.5 h-3.5 mr-1" />
                    Suppressed (Non-Security Query)
                  </span>
                )}
              </div>
            </div>
            <div>
              <span className="text-slate-400">Retrieval Latency:</span>
              <div className="mt-1 text-slate-200 font-mono flex items-center space-x-1">
                <Clock className="w-3.5 h-3.5 text-cyan-400" />
                <span>{data.retrieval_latency_ms} ms</span>
              </div>
            </div>
          </div>

          <div className="text-slate-400">
            Retrieved: <span className="text-white font-bold">{data.results.length}</span> documents
          </div>
        </div>
      )}

      {/* Retrieved Documents Stream */}
      <div className="space-y-4">
        {data?.results.length === 0 ? (
          <div className="p-8 rounded-xl bg-[#0E131F] border border-[#1F293D] text-center text-slate-400 text-xs">
            No security documents returned. Intent gating suppressed irrelevant distractor retrieval.
          </div>
        ) : (
          data?.results.map((doc) => (
            <div key={doc.chunk_id} className="p-6 rounded-xl bg-[#0E131F] border border-[#1F293D] space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <span className="px-2 py-0.5 rounded text-[11px] font-mono bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
                    {doc.chunk_id}
                  </span>
                  <span className="text-xs text-slate-400 font-mono truncate">{doc.source}</span>
                </div>
                <div className="text-xs font-mono text-emerald-400 font-semibold">
                  BM25 Score: {doc.score}
                </div>
              </div>
              <p className="text-sm text-slate-200 leading-relaxed bg-[#141B2D] p-4 rounded-lg border border-[#1F293D]">
                {doc.content}
              </p>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
