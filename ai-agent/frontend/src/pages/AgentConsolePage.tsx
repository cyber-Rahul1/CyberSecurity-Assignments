import React, { useState } from 'react';
import { Send, Bot, User, BookOpen, Layers, Terminal, Sparkles, Copy, Check } from 'lucide-react';
import { sendChatMessage } from '../services/api';
import { ChatMessage, RetrievedReference } from '../types';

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

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMsg: ChatMessage = { role: 'user', content: input.trim() };
    const updatedMessages = [...messages, userMsg];
    setMessages(updatedMessages);
    setInput('');
    setIsLoading(true);

    try {
      const response = await sendChatMessage(updatedMessages, undefined, useRag);
      setMessages((prev) => [...prev, { role: 'assistant', content: response.response }]);
      setReferences(response.references);
      setLastIntent(response.intent);
      setLastLatency({
        inference: response.inference_latency_ms,
        retrieval: response.retrieval_latency_ms,
      });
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
    <div className="flex h-full w-full overflow-hidden">
      {/* Main Chat Stream */}
      <div className="flex-1 flex flex-col justify-between h-full bg-[#080B12]">
        {/* Chat Header */}
        <div className="p-4 border-b border-[#1F293D] bg-[#0E131F] flex items-center justify-between">
          <div>
            <h2 className="text-sm font-bold text-white uppercase tracking-wider flex items-center space-x-2">
              <Bot className="w-4 h-4 text-cyan-400" />
              <span>AI Agent Interaction Console</span>
            </h2>
            <p className="text-xs text-slate-400">Live native BF16 inference through fine-tuned adapter</p>
          </div>
          <div className="flex items-center space-x-3 text-xs">
            <label className="flex items-center space-x-2 cursor-pointer text-slate-300">
              <input
                type="checkbox"
                checked={useRag}
                onChange={(e) => setUseRag(e.target.checked)}
                className="rounded border-[#1F293D] bg-[#141B2D] text-cyan-500 focus:ring-0"
              />
              <span>Selective RAG</span>
            </label>
            <button
              onClick={() => setMessages([messages[0]])}
              className="px-2.5 py-1 rounded bg-[#141B2D] border border-[#1F293D] text-slate-400 hover:text-white"
            >
              Clear
            </button>
          </div>
        </div>

        {/* Messages Scroll Area */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex items-start space-x-3 max-w-3xl ${
                msg.role === 'user' ? 'ml-auto flex-row-reverse space-x-reverse' : ''
              }`}
            >
              <div
                className={`p-2 rounded-lg flex-shrink-0 ${
                  msg.role === 'user'
                    ? 'bg-cyan-500/10 border border-cyan-500/30 text-cyan-400'
                    : 'bg-emerald-500/10 border border-emerald-500/30 text-emerald-400'
                }`}
              >
                {msg.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>
              <div
                className={`group relative p-4 rounded-xl text-sm leading-relaxed border ${
                  msg.role === 'user'
                    ? 'bg-cyan-950/20 border-cyan-500/30 text-slate-100'
                    : 'bg-[#0E131F] border-[#1F293D] text-slate-200'
                }`}
              >
                <div className="whitespace-pre-wrap">{msg.content}</div>
                {msg.role === 'assistant' && (
                  <button
                    onClick={() => handleCopy(msg.content, idx)}
                    className="absolute top-2 right-2 p-1.5 rounded bg-[#141B2D] text-slate-400 opacity-0 group-hover:opacity-100 transition-opacity hover:text-white"
                  >
                    {copiedIndex === idx ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
                  </button>
                )}
              </div>
            </div>
          ))}

          {isLoading && (
            <div className="flex items-start space-x-3">
              <div className="p-2 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
                <Bot className="w-4 h-4 animate-spin" />
              </div>
              <div className="p-4 rounded-xl bg-[#0E131F] border border-[#1F293D] text-xs text-slate-400 flex items-center space-x-2">
                <Sparkles className="w-3.5 h-3.5 text-cyan-400 animate-pulse" />
                <span>Generating response with fine-tuned adapter...</span>
              </div>
            </div>
          )}
        </div>

        {/* Input Bar */}
        <form onSubmit={handleSubmit} className="p-4 border-t border-[#1F293D] bg-[#0E131F] flex space-x-3">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type a cybersecurity query (e.g. 'How does AS-REP roasting work?' or 'Scan ports on 127.0.0.1')..."
            className="flex-1 bg-[#141B2D] border border-[#1F293D] rounded-lg px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500/50"
          />
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="px-5 py-2.5 rounded-lg bg-cyan-500 text-slate-950 font-semibold text-sm hover:bg-cyan-400 disabled:opacity-50 flex items-center space-x-2"
          >
            <span>Send</span>
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>

      {/* Right Inspector Drawer */}
      <div className="w-80 border-l border-[#1F293D] bg-[#0E131F] flex flex-col justify-between p-4 overflow-y-auto">
        <div className="space-y-6">
          {/* Registered Tools Drawer */}
          <div>
            <h3 className="text-xs uppercase font-bold text-slate-400 tracking-wider flex items-center space-x-2">
              <Terminal className="w-3.5 h-3.5 text-cyan-400" />
              <span>Registered Tools</span>
            </h3>
            <div className="mt-3 p-3 rounded-lg bg-[#141B2D] border border-[#1F293D] text-xs space-y-2 font-mono">
              <div className="flex items-center space-x-2 text-cyan-300">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                <span>nmap_port_scan</span>
              </div>
              <div className="flex items-center space-x-2 text-cyan-300">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                <span>http_request_juice_shop</span>
              </div>
              <div className="flex items-center space-x-2 text-cyan-300">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                <span>get_juice_shop_challenge_status</span>
              </div>
            </div>
          </div>

          <div>
            <h3 className="text-xs uppercase font-bold text-slate-400 tracking-wider flex items-center space-x-2">
              <Layers className="w-3.5 h-3.5 text-cyan-400" />
              <span>Execution Metadata</span>
            </h3>
            <div className="mt-3 p-3 rounded-lg bg-[#141B2D] border border-[#1F293D] text-xs space-y-2">
              <div className="flex justify-between">
                <span className="text-slate-400">Detected Intent:</span>
                <span className="text-slate-200 font-mono">{lastIntent || 'None'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Inference Latency:</span>
                <span className="text-slate-200 font-mono">
                  {lastLatency ? `${lastLatency.inference} ms` : '-'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Retrieval Latency:</span>
                <span className="text-slate-200 font-mono">
                  {lastLatency ? `${lastLatency.retrieval} ms` : '-'}
                </span>
              </div>
            </div>
          </div>

          <div>
            <h3 className="text-xs uppercase font-bold text-slate-400 tracking-wider flex items-center space-x-2">
              <BookOpen className="w-3.5 h-3.5 text-emerald-400" />
              <span>Retrieved Security Context</span>
            </h3>
            {references.length === 0 ? (
              <div className="mt-3 p-4 rounded-lg bg-[#141B2D]/40 border border-[#1F293D] text-xs text-slate-500 text-center">
                No external context injected (intent gating suppressed distractor tokens).
              </div>
            ) : (
              <div className="mt-3 space-y-2">
                {references.map((ref) => (
                  <div key={ref.chunk_id} className="p-3 rounded-lg bg-[#141B2D] border border-[#1F293D] text-xs space-y-1">
                    <div className="flex items-center justify-between text-cyan-400 font-mono text-[10px]">
                      <span>[{ref.chunk_id}]</span>
                      <span>Score: {ref.score}</span>
                    </div>
                    <div className="text-slate-300 line-clamp-3">{ref.content}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="pt-4 border-t border-[#1F293D] text-[11px] text-slate-500 flex items-center justify-between font-mono">
          <span>Qwen3-0.6B • LoRA r8</span>
          <span>BF16 SDPA</span>
        </div>
      </div>
    </div>
  );
};
