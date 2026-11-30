import React from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  ShieldAlert,
  Bot,
  Cpu,
  BookOpen,
  FlaskConical,
  History,
  Route,
  Activity,
} from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { fetchModelStatus, fetchHealth } from '../services/api';

export const MainLayout: React.FC = () => {
  const healthQuery = useQuery({ queryKey: ['health'], queryFn: fetchHealth, refetchInterval: 10000 });
  const modelQuery = useQuery({ queryKey: ['modelStatus'], queryFn: fetchModelStatus, refetchInterval: 10000 });

  const navItems = [
    { to: '/', label: 'Overview', icon: Activity },
    { to: '/agent', label: 'AI Agent Console', icon: Bot },
    { to: '/model', label: 'Model Studio', icon: Cpu },
    { to: '/knowledge', label: 'RAG Explorer', icon: BookOpen },
    { to: '/lab', label: 'Lab Console', icon: FlaskConical },
    { to: '/runs', label: 'Run History', icon: History },
    { to: '/trajectories', label: 'Trajectories', icon: Route },
  ];

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#080B12] text-slate-100 font-sans">
      {/* Sidebar */}
      <aside className="w-64 flex-shrink-0 border-r border-[#1F293D] bg-[#0E131F] flex flex-col justify-between">
        <div>
          {/* Logo & Header */}
          <div className="p-5 border-b border-[#1F293D] flex items-center space-x-3">
            <div className="p-2 rounded-lg bg-cyan-500/10 border border-cyan-500/30 text-cyan-400">
              <ShieldAlert className="w-6 h-6" />
            </div>
            <div>
              <h1 className="font-bold text-sm tracking-wide text-white uppercase">Cyber Agent</h1>
              <p className="text-xs text-slate-400">Qwen3-0.6B Fine-Tuned</p>
            </div>
          </div>

          {/* Navigation */}
          <nav className="p-3 space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `flex items-center space-x-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                      isActive
                        ? 'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30 shadow-sm'
                        : 'text-slate-400 hover:text-slate-200 hover:bg-[#141B2D]'
                    }`
                  }
                >
                  <Icon className="w-4 h-4 flex-shrink-0" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </nav>
        </div>

        {/* System Pill Footer */}
        <div className="p-4 border-t border-[#1F293D] bg-[#0A0E17]/60 text-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-slate-400">Model Engine:</span>
            <span className={`px-2 py-0.5 rounded font-mono text-[10px] ${
              modelQuery.data?.adapter_loaded ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
            }`}>
              {modelQuery.data?.adapter_loaded ? 'LoRA Active' : 'Unloaded'}
            </span>
          </div>
          <div className="flex items-center justify-between text-slate-400">
            <span>Hardware:</span>
            <span className="text-slate-300 font-mono text-[10px]">
              {healthQuery.data?.gpu_available ? 'NVIDIA GPU' : 'CPU'}
            </span>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto bg-[#080B12]">
        <Outlet />
      </main>
    </div>
  );
};
