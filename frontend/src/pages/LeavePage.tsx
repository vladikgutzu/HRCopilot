import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, ApiError } from "../api/client";
import { QueryState } from "../components/QueryState";
import { useLocale } from "../i18n/LocaleContext";
import type { LeaveBlockingReason, LeavePage as LeaveData, LeavePreview, LeaveRequest, LeaveType, UserRole } from "../types/api";

const pill: Record<LeaveRequest["status"], string> = {
  pending: "bg-orange-100 text-orange-800 ring-orange-200",
  approved: "bg-emerald-100 text-emerald-800 ring-emerald-200",
  rejected: "bg-red-100 text-red-800 ring-red-200",
  cancelled: "bg-slate-200 text-slate-700 ring-slate-300",
};
const statusLabel: Record<LeaveRequest["status"], string> = { pending: "În așteptare", approved: "Aprobat", rejected: "Respins", cancelled: "Anulat" };
const blockedReason: Record<LeaveBlockingReason, string> = {
  overlapping_leave: "Perioada se suprapune cu o altă cerere de concediu activă.",
  insufficient_balance: "Soldul disponibil nu acoperă numărul de zile selectat.",
};

export function LeavePage({ role }: { role: UserRole }) {
  const { t } = useLocale();
  const qc = useQueryClient();
  const [typeId, setTypeId] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [note, setNote] = useState("");
  const types = useQuery({ queryKey: ["leave-types"], queryFn: () => api<LeaveType[]>("/leave-types") });
  const requests = useQuery({ queryKey: ["leave-requests"], queryFn: () => api<LeaveData>("/leave-requests") });
  const refresh = () => qc.invalidateQueries({ queryKey: ["leave-requests"] });
  const payload = () => ({ type_id: typeId, start_date: start, end_date: end, note: note.trim() || null });
  const preview = useMutation({ mutationFn: () => api<LeavePreview>("/leave-requests/preview", { method: "POST", body: JSON.stringify(payload()) }) });
  const create = useMutation({
    mutationFn: () => api("/leave-requests", { method: "POST", body: JSON.stringify(payload()) }),
    onSuccess: () => { refresh(); preview.reset(); setNote(""); },
  });
  const approve = useMutation({
    mutationFn: async (id: string) => {
      try {
        return await api(`/leave-requests/${id}/approve`, { method: "POST", body: JSON.stringify({}) });
      } catch (error) {
        if (!(error instanceof ApiError) || error.status !== 409 || !error.message.includes("Coverage warning")) throw error;
        const reason = window.prompt("Acoperirea minimă a departamentului nu este asigurată. Introduceți motivul aprobării:", "");
        if (!reason?.trim()) throw error;
        return api(`/leave-requests/${id}/approve`, { method: "POST", body: JSON.stringify({ coverage_override_reason: reason.trim() }) });
      }
    },
    onSuccess: refresh,
  });
  const cancel = useMutation({ mutationFn: (id: string) => api(`/leave-requests/${id}/cancel`, { method: "POST" }), onSuccess: refresh });
  const cancelLabel = (item: LeaveRequest) => item.status === "pending" ? "Anulează" : role === "employee" ? "Solicită anularea" : "Confirmă anularea";
  const blocked = (preview.data?.blocking_reasons.length ?? 0) > 0;

  const pendingCount = requests.data?.items.filter((item) => item.status === "pending").length ?? 0;
  return <div className="mx-auto max-w-[1500px]">
    <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between"><div><p className="text-sm font-medium text-[#d94c4c]">Requests · Leave</p><h1 className="mt-1 text-3xl font-bold">{t.leave}</h1><p className="mt-2 text-slate-500">Cereri, solduri și aprobări într-un singur flux controlat.</p></div><div className="rounded-xl border border-slate-200 bg-white px-5 py-3 shadow-sm"><p className="text-xs text-slate-400">În așteptare</p><p className="text-2xl font-bold text-amber-700">{pendingCount}</p></div></div>
    <div className="mt-6 grid gap-6 xl:grid-cols-[370px_1fr]">
      <form onSubmit={(event) => { event.preventDefault(); preview.mutate(); }} className="h-fit rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="border-b border-slate-100 pb-4"><h2 className="text-lg font-bold">Cerere nouă</h2><p className="mt-1 text-xs text-slate-400">Sistemul verifică automat soldul și conflictele.</p></div>
        <select required value={typeId} onChange={(event) => setTypeId(event.target.value)} className="mt-4 w-full rounded-lg border p-3">
          <option value="">Tip concediu</option>
          {types.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
        <label className="mt-3 block text-sm font-medium" htmlFor="leave-start">Data de început</label>
        <input id="leave-start" required type="date" value={start} onChange={(event) => setStart(event.target.value)} className="mt-1 w-full rounded-lg border p-3" />
        <label className="mt-3 block text-sm font-medium" htmlFor="leave-end">Data de sfârșit</label>
        <input id="leave-end" required type="date" value={end} onChange={(event) => setEnd(event.target.value)} className="mt-1 w-full rounded-lg border p-3" />
        <label className="mt-3 block text-sm font-medium" htmlFor="leave-note">Explicație</label>
        <textarea id="leave-note" value={note} onChange={(event) => setNote(event.target.value)} maxLength={1000} rows={4} placeholder="Descrieți motivul sau informațiile importante pentru manager" className="mt-1 w-full resize-y rounded-lg border p-3" />
        <p className="mt-1 text-right text-xs text-slate-500">{note.length}/1000</p>
        <button className="mt-3 w-full rounded-xl bg-[#e85d5d] p-3 font-semibold text-white hover:bg-[#d94c4c]">Verifică perioada</button>
        {preview.isError && <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-800">Nu se poate verifica perioada: {preview.error.message}</p>}
        {create.isError && <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-800">Cererea nu poate fi trimisă: {create.error.message}</p>}
        {preview.data && <div className="mt-4 rounded-lg bg-slate-50 p-4 text-sm">
          <p>Zile lucrătoare: {preview.data.chargeable_days}</p>
          <p>Sold proiectat: {preview.data.projected_balance}</p>
          {preview.data.blocking_reasons.map((reason) => <p key={reason} role="alert" className="mt-2 font-medium text-red-700">{blockedReason[reason]}</p>)}
          {preview.data.coverage_warning && <p className="mt-2 font-medium text-amber-700">Perioada poate reduce acoperirea minimă a departamentului; managerul va trebui să justifice aprobarea.</p>}
          <button type="button" disabled={blocked || create.isPending} onClick={() => create.mutate()} className="mt-3 rounded-lg bg-emerald-700 px-4 py-2 text-white disabled:cursor-not-allowed disabled:opacity-40">Trimite cererea</button>
        </div>}
      </form>
      <QueryState loading={requests.isLoading} error={requests.isError} retry={() => requests.refetch()}>
        <div className="space-y-4">{requests.data?.items.map((item) => <article key={item.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div><h2 className="text-lg font-semibold">{role === "employee" ? item.leave_type_name : item.employee_name}</h2><p className="text-sm text-slate-500">{role === "employee" ? item.department_name : `${item.employee_title} · ${item.department_name}`}</p></div>
            <span className={`rounded-full px-3 py-1 text-xs font-semibold uppercase ring-1 ${pill[item.status]}`}>{statusLabel[item.status]}</span>
          </div>
          <dl className="mt-4 grid gap-x-6 gap-y-3 rounded-xl border border-slate-100 bg-slate-50/70 p-4 text-sm sm:grid-cols-2">
            {role !== "employee" && <><div><dt className="text-slate-500">E-mail</dt><dd className="font-medium">{item.employee_email}</dd></div><div><dt className="text-slate-500">Tip concediu</dt><dd className="font-medium">{item.leave_type_name}</dd></div></>}
            <div><dt className="text-slate-500">Data de început</dt><dd className="font-medium">{item.start_date}</dd></div>
            <div><dt className="text-slate-500">Data de sfârșit</dt><dd className="font-medium">{item.end_date}</dd></div>
            <div><dt className="text-slate-500">Durată</dt><dd className="font-medium">{item.chargeable_days} zile lucrătoare</dd></div>
            <div><dt className="text-slate-500">Cerere creată</dt><dd className="font-medium">{new Date(item.created_at).toLocaleString("ro-RO")}</dd></div>
          </dl>
          <div className="mt-3 rounded-lg border border-slate-200 p-4 text-sm"><p className="font-medium text-slate-700">Explicația angajatului</p><p className="mt-1 whitespace-pre-wrap text-slate-600">{item.note || "Nu a fost furnizată nicio explicație."}</p></div>
          {item.decision_reason && <p className="mt-2 text-sm text-red-700"><span className="font-medium">Motiv respingere:</span> {item.decision_reason}</p>}
          {item.coverage_override_reason && <p className="mt-2 text-sm text-amber-700"><span className="font-medium">Motiv aprobare excepțională:</span> {item.coverage_override_reason}</p>}
          {item.cancellation_requested && <p className="mt-2 text-sm font-medium text-orange-700">Anularea a fost solicitată</p>}
          {approve.isError && <p role="alert" className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-800">Cererea nu poate fi aprobată: {approve.error.message}</p>}
          <div className="mt-4 flex gap-2">
            {role !== "employee" && item.status === "pending" && <button onClick={() => approve.mutate(item.id)} className="rounded-lg bg-emerald-700 px-4 py-2 text-sm text-white">Aprobă</button>}
            {(item.status === "pending" || item.status === "approved") && !(role !== "employee" && item.status === "approved" && !item.cancellation_requested) && <button onClick={() => cancel.mutate(item.id)} className="rounded-lg border border-red-300 px-4 py-2 text-sm font-medium text-red-700 hover:bg-red-50">{cancelLabel(item)}</button>}
          </div>
        </article>)}</div>
      </QueryState>
    </div>
  </div>;
}
