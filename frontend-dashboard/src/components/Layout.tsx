import React, { useState, useEffect } from 'react';
import { NavLink, Outlet, useNavigate, useLocation } from 'react-router-dom';
import {
  ShieldAlert,
  LayoutDashboard,
  Target,
  Radar,
  Bug,
  FileText,
  Settings,
  LogOut,
  Sun,
  Moon,
  AlertTriangle,
  Menu,
  X
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { api } from '../services/api';

export const Layout: React.FC = () => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [isSimulatedErrorActive, setIsSimulatedErrorActive] = useState(() => api.isFailNextApi());

  // Close mobile drawer on route change
  useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname]);

  // Close mobile drawer on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setMobileMenuOpen(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const toggleSimulatedError = () => {
    const nextVal = !isSimulatedErrorActive;
    api.setFailNextApi(nextVal);
    setIsSimulatedErrorActive(nextVal);
  };

  const navItems = [
    { label: 'Dashboard', path: '/', icon: LayoutDashboard },
    { label: 'Targets', path: '/targets', icon: Target },
    { label: 'Scans', path: '/scans', icon: Radar },
    { label: 'Findings', path: '/findings', icon: Bug },
    { label: 'Reports', path: '/reports', icon: FileText },
    { label: 'Settings', path: '/settings', icon: Settings },
  ];

  // Reusable navigation content for both desktop sidebar and mobile drawer
  const renderNavContent = (onItemClick?: () => void) => (
    <>
      {/* Brand Header */}
      <div className="h-16 px-6 flex items-center justify-between border-b app-border shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center text-emerald-500 dark:text-emerald-400">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <div>
            <span className="font-bold tracking-tight text-sm text-app-main block">
              APEX<span className="text-emerald-500 dark:text-emerald-400">SHIELD</span>
            </span>
            <span className="text-[10px] text-app-dim tracking-widest block uppercase font-mono">SecOps v2.4</span>
          </div>
        </div>

        {/* Close button inside mobile drawer */}
        {onItemClick && (
          <button
            onClick={onItemClick}
            className="p-1.5 text-app-muted hover:text-app-main rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800/50 cursor-pointer transition md:hidden"
            aria-label="Close menu"
          >
            <X className="w-5 h-5" />
          </button>
        )}
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              onClick={onItemClick}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  isActive
                    ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 font-semibold'
                    : 'text-app-muted hover:text-app-main hover:bg-slate-100 dark:hover:bg-slate-800/40'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      {/* Chaos / Test Error Bar */}
      <div className="p-3 mx-3 mb-2 rounded-lg subtle-bg border app-border text-xs shrink-0">
        <div className="flex items-center justify-between text-app-muted mb-1">
          <span className="flex items-center gap-1.5 font-mono text-[11px] font-medium text-app-main">
            <AlertTriangle className="w-3.5 h-3.5 text-amber-500 dark:text-amber-400 shrink-0" /> Chaos Mode
          </span>
          <input
            type="checkbox"
            checked={isSimulatedErrorActive}
            onChange={toggleSimulatedError}
            className="accent-emerald-500 cursor-pointer"
            title="Fail next API request (Error handling demo)"
          />
        </div>
        <span className="text-[10px] text-app-dim block leading-tight">
          Trigger next API failure to inspect handled error state
        </span>
      </div>

      {/* User footer */}
      <div className="p-3 border-t app-border flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2 overflow-hidden">
          <div className="w-8 h-8 rounded-full subtle-bg flex items-center justify-center text-xs font-semibold text-emerald-600 dark:text-emerald-400 border app-border shrink-0">
            {user?.name?.slice(0, 2).toUpperCase() || 'SA'}
          </div>
          <div className="overflow-hidden">
            <p className="text-xs font-medium text-app-main truncate">{user?.name || 'Security Lead'}</p>
            <p className="text-[10px] text-app-dim truncate">{user?.email || 'analyst@apex.corp'}</p>
          </div>
        </div>
        <div className="flex items-center gap-1 shrink-0">
          <button
            onClick={toggleTheme}
            className="p-1.5 text-app-muted hover:text-app-main rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800/50 cursor-pointer transition"
            title="Toggle theme"
            aria-label="Toggle theme"
          >
            {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
          <button
            onClick={handleLogout}
            className="p-1.5 text-app-muted hover:text-rose-500 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800/50 cursor-pointer transition"
            title="Log out"
            aria-label="Log out"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </>
  );

  return (
    <div className="h-screen h-[100dvh] w-screen flex overflow-hidden app-bg text-app-main relative">
      {/* Sidebar Desktop - Fixed viewport height, never scrolls with page content */}
      <aside className="hidden md:flex flex-col w-64 h-full border-r app-border sidebar-bg shrink-0 z-20 select-none">
        {renderNavContent()}
      </aside>

      {/* Mobile Drawer Backdrop */}
      <div
        className={`fixed inset-0 bg-black/60 backdrop-blur-xs z-40 md:hidden transition-opacity duration-300 ${
          mobileMenuOpen ? 'opacity-100 pointer-events-auto' : 'opacity-0 pointer-events-none'
        }`}
        onClick={() => setMobileMenuOpen(false)}
        aria-hidden="true"
      />

      {/* Mobile Slide-out Drawer Sidebar */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 w-72 max-w-[85vw] h-full h-[100dvh] sidebar-bg border-r app-border flex flex-col shadow-2xl md:hidden transition-transform duration-300 ease-in-out ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
        aria-label="Mobile navigation"
      >
        {renderNavContent(() => setMobileMenuOpen(false))}
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col h-full h-[100dvh] min-w-0 overflow-hidden">
        {/* Mobile / Tablet Header */}
        <header className="md:hidden h-14 border-b app-border px-4 flex items-center justify-between sidebar-bg shrink-0 z-10">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="p-2 -ml-2 text-app-muted hover:text-app-main rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800/50 cursor-pointer transition"
              aria-label="Open navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-2">
              <ShieldAlert className="w-5 h-5 text-emerald-500 dark:text-emerald-400 shrink-0" />
              <span className="font-bold text-sm text-app-main tracking-tight">
                APEX<span className="text-emerald-500 dark:text-emerald-400">SHIELD</span>
              </span>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              onClick={toggleTheme}
              className="p-2 text-app-muted hover:text-app-main rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800/50 transition cursor-pointer"
              title="Toggle theme"
              aria-label="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <button
              onClick={handleLogout}
              className="p-2 text-app-muted hover:text-rose-500 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800/50 transition cursor-pointer"
              title="Log out"
              aria-label="Log out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </header>

        {/* Scrollable Page Content */}
        <main className="flex-1 overflow-y-auto overscroll-contain p-3 sm:p-6 lg:p-8 pb-16 sm:pb-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
