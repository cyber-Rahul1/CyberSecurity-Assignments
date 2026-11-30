import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Send, Bot, User, BookOpen, Layers, Terminal, Sparkles, Copy, Check, Shield, Cpu, RefreshCw, Loader2, ChevronDown, ChevronRight, Activity, Clock, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { sendChatMessage } from '../services/api';
import { ChatMessage, RetrievedReference, ToolExecutionRecord } from '../types';

export const AgentConsolePage: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      content: 'I am your fine-tuned cybersecurity lab assistant (Qwen3-0.6B + LoRA). Ask me about reconnaissance, vulnerabilities, Active Directory attack paths, or OWASP Juice Shop challenges.',
    },
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [references, setReferences] = useState<RetrievedReference[]>([]);
  const [lastIntent, setLastIntent] = useState<string | null>(null);
  const [lastLatency, setLastLatency] = useState<{ inference: number; retrieval: number } | null>(null);
  const [useRag, setUseRag] = useState(true);
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);
  const [expandedTools, setExpandedTools] = useState<Record<string, boolean>>({});

  const [lastTokens, setLastTokens] = useState<{ input: number; output: number } | null>(null);

  const toggleToolExpand = (id: string) => {
    setExpandedTools((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMsg: ChatMessage = { role: 'user', content: input.trim() };
    const updatedMessages = [...messages, userMsg];
    setMessages(updatedMessages);
    setInput('');
    setIsLoading(true);
    setReferences([]);
    setLastIntent(null);
    setLastLatency(null);
    setLastTokens(null);

    try {
      const response = await sendChatMessage(updatedMessages, undefined, useRag);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: response.response,
          tool_events: response.tool_events,
          timeline: response.timeline,
        },
      ]);
      setReferences(response.references);
      setLastIntent(response.intent);
      setLastLatency({
        inference: response.inference_latency_ms,
        retrieval: response.retrieval_latency_ms,
      });
      if (response.input_tokens !== undefined && response.output_tokens !== undefined) {
        setLastTokens({
          input: response.input_tokens,
          output: response.output_tokens,
        });
      }
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: `Error communicating with model: ${err.message}` },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCopy = (text: string, idx: number) => {
    navigator.clipboard.writeText(text);
    setCopiedIndex(idx);
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  return (
    <div className="flex h-full w-full overflow-hidden bg-[#06080F]">
      {/* Main Chat Stream */}
      <div className="flex-1 flex flex-col justify-between h-full relative">
        {/* Chat Header with Glass Effect */}
        <div className="px-6 py-4 border-b border-[#1B2438]/80 bg-[#0A0E1C]/80 backdrop-blur-md flex items-center justify-between z-10">
          <div className="flex items-center space-x-3">
            <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-400">
              <Bot className="w-5 h-5 text-cyan-400" />
            </div>
            <div>
              <h2 className="text-sm font-bold text-white uppercase tracking-wider flex items-center space-x-2 font-mono">
                <span>AI Agent Interaction Console</span>
              </h2>
              <p className="text-xs text-slate-400 flex items-center space-x-2 mt-0.5">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
                <span>Live native BF16 inference through fine-tuned LoRA adapter</span>
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-3 text-xs">
            <label className="flex items-center space-x-2.5 cursor-pointer text-slate-300 px-3 py-1.5 rounded-lg bg-[#111728] border border-[#1E293B] hover:border-cyan-500/40 transition-colors">
              <input
                type="checkbox"
                checked={useRag}
                onChange={(e) => setUseRag(e.target.checked)}
                className="rounded border-[#2A3754] bg-[#0A0E1C] text-cyan-500 focus:ring-0 focus:ring-offset-0 cursor-pointer"
              />
              <span className="font-medium text-xs">Selective RAG</span>
            </label>
            <button
              onClick={() => setMessages([messages[0]])}
              className="px-3 py-1.5 rounded-lg bg-[#111728] border border-[#1E293B] text-slate-400 hover:text-white hover:border-slate-600 transition-colors font-medium text-xs flex items-center space-x-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Clear</span>
            </button>
          </div>
        </div>

        {/* Messages Scroll Area */}
        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex items-start space-x-3.5 max-w-4xl transition-all duration-200 ${
                msg.role === 'user' ? 'ml-auto flex-row-reverse space-x-reverse' : ''
              }`}
            >
              {/* Message Avatar */}
              <div
                className={`p-2.5 rounded-xl flex-shrink-0 shadow-lg ${
                  msg.role === 'user'
                    ? 'bg-gradient-to-br from-cyan-500/20 to-blue-600/30 border border-cyan-500/40 text-cyan-300 shadow-cyan-500/10'
                    : 'bg-gradient-to-br from-emerald-500/20 to-teal-600/20 border border-emerald-500/40 text-emerald-300 shadow-emerald-500/10'
                }`}
              >
                {msg.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>

              {/* Message Body */}
              <div
                className={`group relative p-4 rounded-2xl text-sm leading-relaxed border shadow-md transition-all ${
                  msg.role === 'user'
                    ? 'bg-gradient-to-br from-cyan-950/40 via-[#0E1B33]/60 to-blue-950/30 border-cyan-500/30 text-slate-100 rounded-tr-sm'
                    : 'bg-[#0D1221]/80 backdrop-blur-md border-[#1F2B45] text-slate-200 rounded-tl-sm'
                }`}
              >
                {/* Tool Execution Timeline */}
                {msg.tool_events && msg.tool_events.length > 0 && (
                  <div className="mb-3.5 space-y-2">
                    <div className="text-[11px] uppercase font-bold tracking-wider text-cyan-400 font-mono flex items-center space-x-1.5">
                      <Terminal className="w-3.5 h-3.5" />
                      <span>ReAct Tool Execution Timeline ({msg.tool_events.length})</span>
                    </div>
                    {msg.tool_events.map((evt, evtIdx) => {
                      const toolId = `${idx}-${evtIdx}`;
                      const isExpanded = expandedTools[toolId] ?? true;
                      const isSuccess = evt.status === 'completed';
                      return (
                        <div
                          key={evtIdx}
                          className="rounded-xl border border-[#232F48] bg-[#0A0E1C] overflow-hidden text-xs shadow-inner"
                        >
                          <div
                            onClick={() => toggleToolExpand(toolId)}
                            className="px-3.5 py-2.5 bg-[#101628] flex items-center justify-between cursor-pointer hover:bg-[#141B33] transition-colors"
                          >
                            <div className="flex items-center space-x-2 font-mono">
                              {isExpanded ? (
                                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
                              ) : (
                                <ChevronRight className="w-3.5 h-3.5 text-slate-400" />
                              )}
                              <span className="font-bold text-cyan-300">{evt.tool_name}</span>
                              <span className="text-slate-500">•</span>
                              <span className="text-slate-400 flex items-center space-x-1">
                                <Clock className="w-3 h-3 text-slate-500" />
                                <span>{evt.duration_ms} ms</span>
                              </span>
                            </div>
                            <div className="flex items-center space-x-2">
                              {isSuccess ? (
                                <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                                  <CheckCircle2 className="w-3 h-3" />
                                  <span>completed</span>
                                </span>
                              ) : (
                                <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20">
                                  <AlertTriangle className="w-3 h-3" />
                                  <span>{evt.status}</span>
                                </span>
                              )}
                            </div>
                          </div>

                          {isExpanded && (
                            <div className="p-3.5 space-y-2.5 border-t border-[#1C253B] font-mono text-[11px]">
                              {/* Timing Breakdown */}
                              {(evt.parse_duration_ms !== undefined || evt.validation_duration_ms !== undefined || evt.exec_duration_ms !== undefined) && (
                                <div className="grid grid-cols-3 gap-2 p-2 rounded-lg bg-[#060810] border border-[#1A2234] text-[10px] text-slate-400">
                                  <div>
                                    <span className="block text-slate-500">Parse</span>
                                    <span className="text-cyan-300">{evt.parse_duration_ms ?? 0} ms</span>
                                  </div>
                                  <div>
                                    <span className="block text-slate-500">Validation</span>
                                    <span className="text-cyan-300">{evt.validation_duration_ms ?? 0} ms</span>
                                  </div>
                                  <div>
                                    <span className="block text-slate-500">Execution</span>
                                    <span className="text-emerald-300">{evt.exec_duration_ms ?? 0} ms</span>
                                  </div>
                                </div>
                              )}
                              <div>
                                <span className="text-slate-400 font-semibold block mb-1">Validated Arguments:</span>
                                <pre className="bg-[#060810] p-2 rounded-lg border border-[#1A2234] text-cyan-300/90 overflow-x-auto whitespace-pre-wrap">
                                  {JSON.stringify(evt.arguments, null, 2)}
                                </pre>
                              </div>
                              {evt.output && (
                                <div>
                                  <span className="text-slate-400 font-semibold block mb-1">Execution Output:</span>
                                  <pre className="bg-[#060810] p-2 rounded-lg border border-[#1A2234] text-emerald-300/90 overflow-x-auto whitespace-pre-wrap max-h-48 overflow-y-auto">
                                    {evt.output}
                                  </pre>
                                </div>
                              )}
                              {evt.error && (
                                <div>
                                  <span className="text-rose-400 font-semibold block mb-1">Error / Rejection Notice:</span>
                                  <pre className="bg-[#060810] p-2 rounded-lg border border-rose-900/40 text-rose-300 overflow-x-auto whitespace-pre-wrap">
                                    {evt.error}
                                  </pre>
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}

                {msg.role === 'user' ? (
                  <div className="whitespace-pre-wrap">{msg.content}</div>
                ) : (
                  <div className="prose prose-invert prose-sm max-w-none prose-p:my-1 prose-ul:my-1 prose-ol:my-1 prose-li:my-0.5 prose-strong:text-cyan-300 prose-strong:font-bold prose-headings:text-white prose-headings:my-2 prose-code:text-cyan-300 prose-code:bg-[#141B2D] prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded prose-code:before:content-none prose-code:after:content-none">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {msg.content}
                    </ReactMarkdown>
                  </div>
                )}
                {msg.role === 'assistant' && (
                  <button
                    onClick={() => handleCopy(msg.content, idx)}
                    className="absolute top-2.5 right-2.5 p-1.5 rounded-lg bg-[#141B2D]/80 border border-[#232F48] text-slate-400 opacity-0 group-hover:opacity-100 transition-opacity hover:text-white hover:bg-[#1E293B]"
                    title="Copy response"
                  >
                    {copiedIndex === idx ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  </button>
                )}
              </div>
            </div>
          ))}

          {/* Loading state with clean circular spinner */}
          {isLoading && (
            <div className="flex items-start space-x-3.5 animate-fadeIn">
              <div className="p-2.5 rounded-xl bg-gradient-to-br from-emerald-500/20 via-cyan-500/20 to-blue-500/20 border border-cyan-500/40 text-cyan-300 shadow-lg shadow-cyan-500/15">
                <Bot className="w-5 h-5 text-cyan-400" />
              </div>
              <div className="p-4 rounded-2xl rounded-tl-sm bg-[#0D1221]/90 backdrop-blur-md border border-cyan-500/30 text-xs text-slate-300 flex items-center space-x-3 shadow-md shadow-cyan-500/5">
                <Loader2 className="w-4 h-4 text-cyan-400 animate-spin flex-shrink-0" />
                <span className="font-mono text-cyan-300 font-medium">Generating response with fine-tuned adapter...</span>
              </div>
            </div>
          )}
        </div>

        {/* Input Bar with Floating Glass Design */}
        <div className="p-4 border-t border-[#1B2438]/80 bg-[#090D1A]/90 backdrop-blur-lg">
          <form onSubmit={handleSubmit} className="flex space-x-3 max-w-5xl mx-auto">
            <div className="relative flex-1">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask about vulnerabilities, Active Directory attacks, or OWASP Juice Shop..."
                disabled={isLoading}
                className="w-full bg-[#101628]/80 border border-[#232F48] rounded-xl px-4 py-3 text-sm text-white placeholder-slate-400 focus:outline-none focus:border-cyan-500/60 focus:ring-1 focus:ring-cyan-500/30 transition-all shadow-inner disabled:opacity-50"
              />
            </div>
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="px-6 py-3 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-bold text-sm disabled:opacity-40 disabled:cursor-not-allowed transition-all shadow-lg shadow-cyan-500/20 hover:shadow-cyan-500/35 flex items-center space-x-2"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin text-slate-950" />
                  <span>Thinking...</span>
                </>
              ) : (
                <>
                  <span>Send</span>
                  <Send className="w-4 h-4" />
                </>
              )}
            </button>
          </form>
        </div>
      </div>

      {/* Right Inspector Drawer with Clean Enterprise Layout */}
      <div className="w-80 border-l border-[#1B2438]/80 bg-[#090D1A]/95 backdrop-blur-xl flex flex-col justify-between p-5 overflow-y-auto shadow-2xl">
        <div className="space-y-6">
          {/* Registered Tools Drawer */}
          <div>
            <h3 className="text-[11px] uppercase font-bold text-slate-400 tracking-wider flex items-center space-x-2 font-mono">
              <Terminal className="w-3.5 h-3.5 text-cyan-400" />
              <span>Registered Tools</span>
            </h3>
            <div className="mt-3 p-3.5 rounded-xl bg-[#0F1424] border border-[#1E293B] text-xs space-y-2.5 font-mono shadow-inner">
              <div className="flex items-center space-x-2.5 text-slate-300">
                <span className="w-2 h-2 rounded-full bg-emerald-400 shadow-sm shadow-emerald-400/50"></span>
                <span className="text-cyan-300 font-semibold">nmap_port_scan</span>
              </div>
              <div className="flex items-center space-x-2.5 text-slate-300">
                <span className="w-2 h-2 rounded-full bg-emerald-400 shadow-sm shadow-emerald-400/50"></span>
                <span className="text-cyan-300 font-semibold">http_request_juice_shop</span>
              </div>
              <div className="flex items-center space-x-2.5 text-slate-300">
                <span className="w-2 h-2 rounded-full bg-emerald-400 shadow-sm shadow-emerald-400/50"></span>
                <span className="text-cyan-300 font-semibold">get_juice_shop_challenge_status</span>
              </div>
            </div>
          </div>

          {/* Execution Metadata */}
          <div>
            <h3 className="text-[11px] uppercase font-bold text-slate-400 tracking-wider flex items-center space-x-2 font-mono">
              <Layers className="w-3.5 h-3.5 text-cyan-400" />
              <span>Execution Telemetry</span>
            </h3>
            <div className="mt-3 p-3.5 rounded-xl bg-[#0F1424] border border-[#1E293B] text-xs space-y-2.5 shadow-inner">
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Detected Intent</span>
                <span className="text-cyan-300 font-mono font-medium px-2 py-0.5 rounded bg-cyan-500/10 border border-cyan-500/20">
                  {lastIntent || 'None'}
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Inference Latency</span>
                <span className="text-slate-200 font-mono">
                  {lastLatency ? `${lastLatency.inference} ms` : '-'}
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Retrieval Latency</span>
                <span className="text-slate-200 font-mono">
                  {lastLatency ? `${lastLatency.retrieval} ms` : '-'}
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Input Tokens</span>
                <span className="text-slate-200 font-mono">
                  {lastTokens ? `${lastTokens.input}` : '-'}
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Output Tokens</span>
                <span className="text-slate-200 font-mono">
                  {lastTokens ? `${lastTokens.output}` : '-'}
                </span>
              </div>
            </div>
          </div>

          {/* Retrieved Security Context */}
          <div>
            <h3 className="text-[11px] uppercase font-bold text-slate-400 tracking-wider flex items-center space-x-2 font-mono">
              <BookOpen className="w-3.5 h-3.5 text-emerald-400" />
              <span>Retrieved Security Context</span>
            </h3>
            {references.length === 0 ? (
              <div className="mt-3 p-4 rounded-xl bg-[#0F1424]/60 border border-[#1E293B] text-xs text-slate-400 text-center leading-relaxed">
                No external context injected (intent gating suppressed distractor tokens).
              </div>
            ) : (
              <div className="mt-3 space-y-2.5">
                {references.map((ref) => (
                  <div key={ref.chunk_id} className="p-3.5 rounded-xl bg-[#0F1424] border border-[#1E293B] text-xs space-y-1.5 shadow-md">
                    <div className="flex items-center justify-between text-cyan-400 font-mono text-[10px]">
                      <span className="font-semibold">[{ref.chunk_id}]</span>
                      <span className="bg-cyan-500/10 px-1.5 py-0.5 rounded border border-cyan-500/20">Score: {ref.score}</span>
                    </div>
                    <div className="text-slate-300 line-clamp-4 leading-relaxed">{ref.content}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Footer Specification */}
        <div className="pt-4 border-t border-[#1B2438] text-[11px] text-slate-400 flex items-center justify-between font-mono">
          <span className="text-cyan-400/80 font-medium">Qwen3-0.6B • LoRA r8</span>
          <span className="bg-[#141B2D] px-2 py-0.5 rounded border border-[#232F48] text-slate-300">BF16 SDPA</span>
        </div>
      </div>
    </div>
  );
};
