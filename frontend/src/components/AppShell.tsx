import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Bell, BriefcaseBusiness, CalendarDays, ChevronDown, LayoutDashboard, LogOut, Menu, Search, ShieldCheck, UserRound, Users, X } from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { api } from "../api/client";
import { useLocale } from "../i18n/LocaleContext";
import type { UserSummary } from "../types/api";
import { AssistantDrawer } from "./AssistantDrawer";

export function AppShell({ user, children }: { user: UserSummary; children: ReactNode }) {
  const { locale, setLocale, t } = useLocale();
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState("");
  const queryClient = useQueryClient();
  const logout = useMutation({ mutationFn: () => api<void>("/auth/logout", { method: "POST" }), onSettled: () => { queryClient.clear(); window.location.assign("/"); } });
  const items = useMemo(() => [
    { to: "/dashboard", label: t.dashboard, icon: LayoutDashboard, group: t.workspace },
    { to: "/employees", label: t.employees, icon: Users, group: t.people },
    ...(user.role === "employee" ? [] : [
      { to: "/recruitment", label: t.recruitment, icon: BriefcaseBusiness, group: t.people },
      { to: "/offboarding", label: t.offboarding, icon: UserRound, group: t.people },
    ]),
    { to: "/leave", label: t.leave, icon: CalendarDays, group: t.requests },
    { to: "/notifications", label: t.notifications, icon: Bell, group: t.requests },
    ...(user.role === "admin" ? [{ to: "/audit", label: t.audit, icon: ShieldCheck, group: t.administration }] : []),
  ], [t, user.role]);
  const visible = items.filter((item) => item.label.toLowerCase().includes(search.toLowerCase()));
  const initials = user.email.slice(0, 2).toUpperCase();
  const sidebar = <>
    <div className="flex h-20 items-center gap-3 border-b border-slate-200 px-5">
      <div className="grid h-10 w-10 place-items-center rounded-xl bg-[#e85d5d] text-sm font-bold text-white shadow-sm">HR</div>
      <div><p className="font-bold text-slate-900">{t.appName}</p><p className="text-xs text-slate-500">{t.peopleOperations}</p></div>
      <button onClick={() => setOpen(false)} className="ml-auto rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden" aria-label={t.close}><X size={19}/></button>
    </div>
    <div className="px-4 pt-4"><label className="relative block"><Search size={16} className="absolute left-3 top-3 text-slate-400"/><span className="sr-only">{t.searchMenu}</span><input value={search} onChange={(event)=>setSearch(event.target.value)} placeholder={t.searchMenu} className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pl-9 pr-3 text-sm outline-none transition focus:border-[#e85d5d] focus:bg-white focus:ring-2 focus:ring-red-100"/></label></div>
    <nav className="flex-1 overflow-y-auto px-3 py-4">
      {[t.workspace,t.people,t.requests,t.administration].map((group) => {
        const grouped = visible.filter((item) => item.group === group);
        if (!grouped.length) return null;
        return <div key={group} className="mb-5"><p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-400">{group}</p><div className="space-y-1">{grouped.map(({to,label,icon:Icon})=><NavLink key={to} to={to} onClick={()=>setOpen(false)} className={({isActive})=>`group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive?"bg-red-50 text-[#d94c4c]":"text-slate-600 hover:bg-slate-100 hover:text-slate-950"}`}><Icon size={19}/><span>{label}</span></NavLink>)}</div></div>;
      })}
    </nav>
    <div className="border-t border-slate-200 p-4"><div className="flex items-center gap-3 rounded-xl bg-slate-50 p-3"><div className="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-slate-900 text-xs font-bold text-white">{initials}</div><div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold text-slate-900">{user.email}</p><p className="text-xs capitalize text-slate-500">{user.role}</p></div><ChevronDown size={16} className="text-slate-400"/></div><button onClick={()=>logout.mutate()} className="mt-3 flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-slate-600 hover:bg-red-50 hover:text-red-700"><LogOut size={17}/>{t.signOut}</button></div>
  </>;
  return <div className="min-h-screen bg-[#f6f7fb]"><aside className="fixed inset-y-0 left-0 z-40 hidden w-72 flex-col border-r border-slate-200 bg-white lg:flex">{sidebar}</aside>{open&&<div className="fixed inset-0 z-50 flex lg:hidden"><button aria-label="Close overlay" className="flex-1 bg-slate-950/40 backdrop-blur-sm" onClick={()=>setOpen(false)}/><aside className="order-first flex w-[18rem] flex-col bg-white shadow-2xl">{sidebar}</aside></div>}<div className="lg:pl-72"><header className="sticky top-0 z-30 flex h-20 items-center gap-4 border-b border-slate-200 bg-white/95 px-4 backdrop-blur sm:px-8"><button aria-label={t.menu} onClick={()=>setOpen(true)} className="rounded-xl border border-slate-200 p-2.5 hover:bg-slate-50 lg:hidden"><Menu size={20}/></button><div><p className="text-xs font-medium uppercase tracking-wider text-slate-400">Internal workspace</p><p className="text-sm font-semibold text-slate-800">People operations</p></div><div className="ml-auto flex items-center gap-2"><NavLink to="/notifications" aria-label={t.notifications} className="relative rounded-xl border border-slate-200 p-2.5 text-slate-500 hover:bg-slate-50"><Bell size={19}/><span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-[#e85d5d] ring-2 ring-white"/></NavLink><select aria-label={t.language} value={locale} onChange={(event)=>setLocale(event.target.value as "ro"|"en")} className="rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm font-medium"><option value="ro">RO</option><option value="en">EN</option></select></div></header><main className="p-4 sm:p-8">{children}</main></div><AssistantDrawer/></div>;
}
