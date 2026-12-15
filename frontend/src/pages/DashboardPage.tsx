import { useQuery } from "@tanstack/react-query";
import { ArrowRight, BriefcaseBusiness, CalendarDays, CheckCircle2, ClipboardList, Clock3, UserMinus, Users } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { QueryState } from "../components/QueryState";
import { useLocale } from "../i18n/LocaleContext";
import type { DashboardSummary } from "../types/api";

const colors = ["bg-blue-50 text-blue-700", "bg-violet-50 text-violet-700", "bg-amber-50 text-amber-700", "bg-emerald-50 text-emerald-700"];

export function DashboardPage() {
  const { t } = useLocale();
  const query = useQuery({ queryKey:["dashboard"], queryFn:()=>api<DashboardSummary>("/dashboard") });
  return <div className="mx-auto max-w-[1500px]">
    <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between"><div><p className="text-sm font-medium text-[#d94c4c]">{t.welcome}</p><h1 className="mt-1 text-3xl font-bold tracking-tight text-slate-950">{query.data?.employee_name??t.dashboard}</h1><p className="mt-2 text-slate-500">O singură vedere pentru recrutare, concedii și plecări.</p></div><div className="flex gap-2"><Link to="/leave" className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm hover:bg-slate-50">Cerere de concediu</Link>{query.data?.role!=="employee"&&<Link to="/recruitment" className="rounded-xl bg-[#e85d5d] px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-[#d94c4c]">Adaugă candidat</Link>}</div></div>
    <QueryState loading={query.isLoading} error={query.isError} retry={()=>query.refetch()}>{query.data&&<>
      <div className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Metric icon={Users} label="Angajați activi" value={query.data.active_staff} note="Vizibili pentru rolul tău" color={colors[0]}/>
        <Metric icon={BriefcaseBusiness} label="Vacanțe active" value={query.data.active_vacancies} note={`${query.data.applications} aplicații în pipeline`} color={colors[1]}/>
        <Metric icon={CalendarDays} label="Concedii în așteptare" value={query.data.pending_leave} note={`${query.data.upcoming_absences} absențe aprobate`} color={colors[2]}/>
        <Metric icon={UserMinus} label="Plecări deschise" value={query.data.open_offboardings} note={`${query.data.overdue_tasks} sarcini întârziate`} color={colors[3]}/>
      </div>
      <div className="mt-6 grid gap-6 xl:grid-cols-[1.35fr_.65fr]">
        <section className="rounded-2xl border border-slate-200 bg-white shadow-sm"><div className="flex items-center justify-between border-b border-slate-100 p-5"><div><h2 className="font-bold text-slate-900">Procese active</h2><p className="mt-1 text-sm text-slate-500">Acțiunile care necesită atenție umană</p></div><span className="rounded-full bg-red-50 px-3 py-1 text-xs font-semibold text-[#d94c4c]">Live</span></div><div className="divide-y divide-slate-100"><Process icon={CalendarDays} title="Cereri de concediu" text={`${query.data.pending_leave} solicitări așteaptă o decizie`} to="/leave"/><Process icon={BriefcaseBusiness} title="Pipeline recrutare" text={`${query.data.applications} aplicații trebuie urmărite`} to="/recruitment"/><Process icon={UserMinus} title="Plecări și predare" text={`${query.data.open_offboardings} procese sunt încă deschise`} to="/offboarding"/></div></section>
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"><h2 className="font-bold text-slate-900">Automatizare</h2><p className="mt-1 text-sm text-slate-500">Ce face sistemul în locul HR-ului</p><div className="mt-5 space-y-4"><Automation icon={CheckCircle2} text="Calculează zilele și soldurile"/><Automation icon={ClipboardList} text="Generează checklisturi și termene"/><Automation icon={Clock3} text="Urmărește progresul și întârzierile"/><Automation icon={CheckCircle2} text="Păstrează auditul deciziilor"/></div><p className="mt-6 rounded-xl bg-amber-50 p-4 text-sm leading-6 text-amber-900">Angajarea, aprobarea concediului și închiderea plecării rămân decizii umane.</p></section>
      </div>
    </>}</QueryState>
  </div>;
}

function Metric({icon:Icon,label,value,note,color}:{icon:typeof Users;label:string;value:number;note:string;color:string}){return <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:shadow-md"><div className="flex items-start justify-between"><div className={`grid h-11 w-11 place-items-center rounded-xl ${color}`}><Icon size={21}/></div><span className="text-xs font-medium text-slate-400">This month</span></div><p className="mt-5 text-3xl font-bold text-slate-950">{value}</p><p className="mt-1 text-sm font-semibold text-slate-700">{label}</p><p className="mt-1 text-xs text-slate-400">{note}</p></section>}
function Process({icon:Icon,title,text,to}:{icon:typeof Users;title:string;text:string;to:string}){return <Link to={to} className="flex items-center gap-4 p-5 transition hover:bg-slate-50"><div className="grid h-10 w-10 place-items-center rounded-xl bg-slate-100 text-slate-600"><Icon size={19}/></div><div className="min-w-0 flex-1"><p className="font-semibold text-slate-900">{title}</p><p className="mt-1 text-sm text-slate-500">{text}</p></div><ArrowRight size={18} className="text-slate-400"/></Link>}
function Automation({icon:Icon,text}:{icon:typeof CheckCircle2;text:string}){return <div className="flex items-center gap-3"><div className="grid h-8 w-8 place-items-center rounded-full bg-emerald-50 text-emerald-700"><Icon size={16}/></div><span className="text-sm font-medium text-slate-700">{text}</span></div>}
