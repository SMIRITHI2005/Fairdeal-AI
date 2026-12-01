import React, { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  Database,
  LayoutDashboard,
  Lock,
  LogOut,
  Menu,
  Scale,
  SearchCode,
  Shield,
  X,
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { LoginModal } from "../components/LoginModal";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/investigations", label: "Investigations", icon: SearchCode, end: false },
  { to: "/fairness-lab", label: "Fairness Lab", icon: Scale, end: false },
  { to: "/data-health", label: "Data Health", icon: Database, end: false },
];

export function MainLayout() {
  const { user, signOut, openLoginModal } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen flex bg-porcelain text-aubergine">
      {/* Compact Sidebar — Deep Aubergine */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-aubergine text-white flex flex-col justify-between transition-transform duration-200 lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div>
          <div className="px-6 py-6 border-b border-white/10 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-champagne/15 border border-champagne/40 flex items-center justify-center">
                <Shield className="w-5 h-5 text-champagne" />
              </div>
              <div>
                <div className="text-base font-semibold tracking-tight text-white">
                  FairDeal <span className="text-champagne">AI</span>
                </div>
                <div className="text-[11px] text-white/60 tracking-wide">
                  F&amp;I Audit Intelligence
                </div>
              </div>
            </div>
            <button
              onClick={() => setMobileOpen(false)}
              className="lg:hidden text-white/70 hover:text-white"
              aria-label="Close navigation"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <nav className="px-3 py-5 space-y-1">
            {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-white/10 text-champagne border-l-2 border-champagne"
                      : "text-white/75 hover:text-white hover:bg-white/5"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{label}</span>
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="p-4 border-t border-white/10 space-y-3">
          {user ? (
            <div className="rounded-lg bg-white/5 border border-white/10 p-3">
              <div className="text-xs font-semibold text-champagne truncate">{user.full_name}</div>
              <div className="text-[11px] text-white/60 truncate">
                {user.role} • @{user.username}
              </div>
              <button
                onClick={signOut}
                className="mt-2.5 w-full flex items-center justify-center gap-1.5 rounded-md bg-white/10 hover:bg-white/15 py-1.5 text-xs font-medium text-white transition-colors"
              >
                <LogOut className="w-3.5 h-3.5" />
                Sign Out
              </button>
            </div>
          ) : (
            <button
              onClick={openLoginModal}
              className="w-full flex items-center justify-center gap-2 rounded-lg bg-champagne text-aubergine font-semibold text-xs py-2.5 hover:bg-champagne/90 transition-colors"
            >
              <Lock className="w-3.5 h-3.5" />
              Manager Sign In
            </button>
          )}
          <div className="text-[10px] text-white/45 leading-relaxed">
            Synthetic dealership dataset • Evidence-first review workflow
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="lg:hidden bg-aubergine text-white px-4 py-3 flex items-center justify-between">
          <button
            onClick={() => setMobileOpen(true)}
            className="p-1.5 rounded-md hover:bg-white/10"
            aria-label="Open navigation"
          >
            <Menu className="w-5 h-5" />
          </button>
          <span className="text-sm font-semibold">
            FairDeal <span className="text-champagne">AI</span>
          </span>
          <div className="w-7" />
        </header>

        <main className="flex-1 px-5 py-6 md:px-10 md:py-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>

      <LoginModal />
    </div>
  );
}
