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
  Sparkles,
} from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { fetchModelStatus, fetchHealth } from '../services/api';

export const MainLayout: React.FC = () => {
  const healthQuery = useQuery({ queryKey: ['health'], queryFn: fetchHealth, refetchInterval: 10000 });
  const modelQuery = useQuery({ queryKey: ['modelStatus'], queryFn: fetchModelStatus, refetchInterval: 10000 });

  const navItems = [
    { to: '/', label: 'Overview', icon: Activity },
    { to: '/agent', label: 'AI Agent Console', icon: Bot, badge: 'Core' },
    { to: '/model', label: 'Model Studio', icon: Cpu },
    { to: '/knowledge', label: 'RAG Explorer', icon: BookOpen },
    { to: '/lab', label: 'Lab Console', icon: FlaskConical },
    { to: '/runs', label: 'Run History', icon: History },
    { to: '/trajectories', label: 'Trajectories', icon: Route },
  ];

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#06080F] text-slate-100 font-sans selection:bg-cyan-500/30 selection:text-cyan-200">
      {/* Sidebar with Glassmorphic Luxury Style */}
      <aside className="w-64 flex-shrink-0 border-r border-[#1B2438] bg-[#0A0D18]/90 backdrop-blur-xl flex flex-col justify-between relative z-20">
        <div>
          {/* Logo & Header */}
          <div className="p-5 border-b border-[#1B2438]/80 flex items-center space-x-3.5">
            <div className="relative">
              <div className="p-2.5 rounded-xl bg-gradient-to-br from-cyan-500/20 via-blue-500/10 to-indigo-500/20 border border-cyan-500/40 text-cyan-400 shadow-lg shadow-cyan-500/10">
                <ShieldAlert className="w-5 h-5 text-cyan-400" />
              </div>
              <span className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-emerald-400 border-2 border-[#0A0D18] rounded-full"></span>
            </div>
            <div>
              <div className="flex items-center space-x-1.5">
                <h1 className="font-extrabold text-sm tracking-wider text-white uppercase font-mono">
                  Cyber<span className="text-cyan-400 font-sans font-bold">Agent</span>
                </h1>
              </div>
              <p className="text-[11px] text-slate-400 font-medium">Qwen3-0.6B Fine-Tuned</p>
            </div>
          </div>

          {/* Navigation */}
          <nav className="p-3 space-y-1.5 mt-2">
            <div className="px-3 py-1.5 text-[10px] uppercase font-bold tracking-wider text-slate-400 font-mono">
              Operations Navigation
            </div>
            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `group flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-medium transition-all duration-200 relative ${
                      isActive
                        ? 'bg-gradient-to-r from-cyan-500/20 to-blue-500/10 text-cyan-300 border border-cyan-500/40 shadow-sm shadow-cyan-500/10 font-semibold'
                        : 'text-slate-400 hover:text-slate-200 hover:bg-[#121829]/70 hover:border-slate-800 border border-transparent'
                    }`
                  }
                >
                  <div className="flex items-center space-x-3">
                    <Icon className="w-4 h-4 flex-shrink-0 transition-transform group-hover:scale-110" />
                    <span>{item.label}</span>
                  </div>
                  {item.badge && (
                    <span className="px-1.5 py-0.5 rounded text-[9px] font-mono uppercase bg-cyan-500/15 text-cyan-400 border border-cyan-500/30">
                      {item.badge}
                    </span>
                  )}
                </NavLink>
              );
            })}
          </nav>
        </div>

        {/* System Pill Footer */}
        <div className="p-4 m-3 rounded-xl border border-[#1E293B]/70 bg-[#0E1424]/80 backdrop-blur-md text-xs space-y-2.5 shadow-inner">
          <div className="flex items-center justify-between">
            <span className="text-slate-400 text-[11px] flex items-center space-x-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-ping"></span>
              <span>Model State</span>
            </span>
            <span className={`px-2 py-0.5 rounded-full font-mono text-[10px] font-semibold border ${
              modelQuery.data?.adapter_loaded
                ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                : 'bg-amber-500/15 text-amber-300 border-amber-500/30'
            }`}>
              {modelQuery.data?.adapter_loaded ? 'LoRA Active' : 'Standby'}
            </span>
          </div>

          <div className="flex items-center justify-between text-slate-400 text-[11px]">
            <span>Acceleration</span>
            <span className="text-slate-200 font-mono text-[10px] font-medium bg-[#141B2D] px-2 py-0.5 rounded border border-[#232F48]">
              {healthQuery.data?.gpu_available ? 'NVIDIA RTX GPU' : 'CPU Host'}
            </span>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto bg-gradient-to-br from-[#06080F] via-[#080C17] to-[#0A0F1E] relative">
        <Outlet />
      </main>
    </div>
  );
};
