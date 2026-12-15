import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api } from "../api/client";
import { useLocale } from "../i18n/LocaleContext";
import type { UserSummary } from "../types/api";

export function LoginPage() {
  const { locale, setLocale, t } = useLocale();
  const queryClient = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const login = useMutation({
    mutationFn: () => api<UserSummary>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
    onSuccess: (user) => queryClient.setQueryData(["current-user"], user),
  });
  const submit = (event: FormEvent) => { event.preventDefault(); login.mutate(); };
  return (
    <main className="grid min-h-screen bg-slate-100 lg:grid-cols-2">
      <section className="hidden bg-slate-950 p-14 text-white lg:flex lg:flex-col lg:justify-between">
        <div className="text-xl font-semibold">{t.appName}</div>
        <div><p className="max-w-lg text-4xl font-semibold leading-tight">HR administration, organized around people and accountable decisions.</p><p className="mt-5 max-w-md text-slate-300">Recruitment, leave and departures remain human-controlled, with clear permissions and auditability.</p></div>
        <p className="text-sm text-slate-400">Single-company workspace · Internal access only</p>
      </section>
      <section className="flex items-center justify-center p-6">
        <form onSubmit={submit} className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <div className="mb-8 flex items-center justify-between"><span className="font-semibold lg:hidden">{t.appName}</span><label className="ml-auto text-sm text-slate-600"><span className="sr-only">{t.language}</span><select aria-label={t.language} value={locale} onChange={(e) => setLocale(e.target.value as "ro" | "en")} className="rounded-lg border border-slate-300 px-3 py-2"><option value="ro">RO</option><option value="en">EN</option></select></label></div>
          <h1 className="text-3xl font-semibold text-slate-950">{t.loginTitle}</h1><p className="mt-2 text-slate-600">{t.loginSubtitle}</p>
          <label className="mt-7 block text-sm font-medium text-slate-700">{t.email}<input required type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-3 outline-none focus:border-slate-700 focus:ring-2 focus:ring-slate-200" /></label>
          <label className="mt-4 block text-sm font-medium text-slate-700">{t.password}<input required minLength={8} type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-3 outline-none focus:border-slate-700 focus:ring-2 focus:ring-slate-200" /></label>
          {login.isError && <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{t.invalidLogin}</p>}
          <button disabled={login.isPending} className="mt-6 w-full rounded-lg bg-slate-950 px-4 py-3 font-medium text-white hover:bg-slate-800 disabled:opacity-60">{login.isPending ? t.signingIn : t.signIn}</button>
        </form>
      </section>
    </main>
  );
}
