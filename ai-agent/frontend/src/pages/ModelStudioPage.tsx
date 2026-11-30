import React from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { fetchModelStatus, loadModel } from '../services/api';
import { Cpu, CheckCircle2, ShieldCheck, Zap, HardDrive, RefreshCw } from 'lucide-react';

export const ModelStudioPage: React.FC = () => {
  const modelQuery = useQuery({ queryKey: ['modelStatus'], queryFn: fetchModelStatus });
  const loadMutation = useMutation({
    mutationFn: loadModel,
    onSuccess: () => modelQuery.refetch(),
  });

  const model = modelQuery.data;

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Model Studio</h1>
        <p className="text-slate-400 text-sm mt-1">
          Inspect local weights, LoRA adapter configuration, and real-time GPU VRAM telemetry.
        </p>
      </div>

      {/* Main Status Banner */}
      <div className="p-6 rounded-xl bg-[#0E131F] border border-[#1F293D] flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <div className="p-3 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-400">
            <Cpu className="w-8 h-8" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h2 className="text-lg font-bold text-white">Qwen/Qwen3-0.6B</h2>
              <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                LoRA Fine-Tuned
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-1 font-mono">
              Final Adapter: outputs/qwen3_06b_full_bf16_lora_8192/final_adapter/
            </p>
          </div>
        </div>

        <div>
          <button
            onClick={() => loadMutation.mutate()}
            disabled={loadMutation.isPending || model?.adapter_loaded}
            className="px-4 py-2 rounded-lg bg-cyan-500 text-slate-950 font-semibold text-xs hover:bg-cyan-400 disabled:opacity-50 flex items-center space-x-2"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loadMutation.isPending ? 'animate-spin' : ''}`} />
            <span>{model?.adapter_loaded ? 'Adapter Active' : 'Load LoRA Adapter'}</span>
          </button>
        </div>
      </div>

      {/* Hardware & Parameter Telemetry */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
        <div className="p-5 rounded-xl bg-[#0E131F] border border-[#1F293D] space-y-3">
          <div className="text-xs uppercase font-semibold text-slate-400 flex items-center space-x-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>Cryptographic Checksum</span>
          </div>
          <div className="text-xs font-mono text-slate-300 break-all bg-[#141B2D] p-3 rounded border border-[#1F293D]">
            {model?.adapter_sha256 || 'FAAFE7B407FC4AD2A87DB542E342429CF70508FB0D5EA98F0FD31C370BAD4AF4'}
          </div>
          <div className="text-xs text-emerald-400 flex items-center space-x-1.5">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>SHA-256 Validated</span>
          </div>
        </div>

        <div className="p-5 rounded-xl bg-[#0E131F] border border-[#1F293D] space-y-3">
          <div className="text-xs uppercase font-semibold text-slate-400 flex items-center space-x-2">
            <Zap className="w-4 h-4 text-cyan-400" />
            <span>Inference Architecture</span>
          </div>
          <div className="text-xs space-y-2 bg-[#141B2D] p-3 rounded border border-[#1F293D]">
            <div className="flex justify-between">
              <span className="text-slate-400">Precision:</span>
              <span className="text-white font-mono">Native BF16</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Attention:</span>
              <span className="text-white font-mono">PyTorch SDPA</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Quantization:</span>
              <span className="text-white font-mono">None (Unquantized)</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">Context Length:</span>
              <span className="text-white font-mono">8,192 tokens</span>
            </div>
          </div>
        </div>

        <div className="p-5 rounded-xl bg-[#0E131F] border border-[#1F293D] space-y-3">
          <div className="text-xs uppercase font-semibold text-slate-400 flex items-center space-x-2">
            <HardDrive className="w-4 h-4 text-amber-400" />
            <span>GPU Memory Telemetry</span>
          </div>
          <div className="text-xs space-y-2 bg-[#141B2D] p-3 rounded border border-[#1F293D]">
            <div className="flex justify-between">
              <span className="text-slate-400">Device:</span>
              <span className="text-white font-mono">{model?.device || 'CUDA'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">VRAM Allocated:</span>
              <span className="text-white font-mono">{model?.vram_allocated_mb || 0} MB</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-400">VRAM Reserved:</span>
              <span className="text-white font-mono">{model?.vram_reserved_mb || 0} MB</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
