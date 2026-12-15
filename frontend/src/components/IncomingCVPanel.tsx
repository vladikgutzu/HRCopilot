import type { CVFacts, IncomingCV, ProcessIncomingResult, Vacancy } from "../types/api";

interface Props {
  items: IncomingCV[];
  vacancies: Vacancy[];
  vacancyId: string;
  pending: boolean;
  result: ProcessIncomingResult | null;
  onVacancyChange: (id: string) => void;
  onProcess: (id: string) => void;
  onOpenPipeline: () => void;
  onReset: () => void;
}

const sourceLabel: Record<IncomingCV["source"], string> = {
  email_demo: "E-mail / pagina Cariere",
  rabota_md_demo: "Rabota.md",
  linkedin_demo: "LinkedIn Jobs",
};

export function IncomingCVPanel({ items, vacancies, vacancyId, pending, result, onVacancyChange, onProcess, onOpenPipeline, onReset }: Props) {
  const facts = result?.candidate.professional_facts as unknown as CVFacts | undefined;
  return <div className="mt-6 grid gap-6 lg:grid-cols-[1.15fr_.85fr]">
    <div className="space-y-4">{result?<article className="rounded-2xl border border-emerald-200 bg-white p-6 shadow-sm"><div className="flex flex-wrap items-start justify-between gap-3"><div><span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-bold text-emerald-800">CV PROCESAT · {result.ai_mode.toUpperCase()}</span><h2 className="mt-3 text-2xl font-bold text-slate-900">{result.candidate.name}</h2><p className="text-sm text-slate-500">{result.candidate.contact_email} · {result.candidate.cv_filename}</p></div><div className="flex gap-2"><button onClick={onReset} className="rounded-xl border border-slate-200 px-4 py-3 text-sm font-semibold text-slate-700">Procesează alt CV</button><button onClick={onOpenPipeline} className="rounded-xl bg-slate-900 px-5 py-3 text-sm font-semibold text-white">Deschide în Pipeline</button></div></div>
      <div className="mt-5 grid gap-4 md:grid-cols-2"><section className="rounded-xl bg-slate-50 p-4"><h3 className="font-bold text-slate-800">Experiență identificată</h3>{facts?.experience.map(item=><div key={`${item.employer}-${item.period}`} className="mt-3"><p className="font-semibold text-slate-800">{item.title}</p><p className="text-sm text-slate-600">{item.employer} · {item.period}</p><p className="mt-1 text-xs italic text-slate-500">Dovadă: “{item.evidence}”</p></div>)}</section><section className="rounded-xl bg-slate-50 p-4"><h3 className="font-bold text-slate-800">Competențe confirmate în CV</h3><div className="mt-3 flex flex-wrap gap-2">{facts?.skills.map(item=><span title={item.evidence} key={item.name} className="rounded-full bg-blue-100 px-3 py-1 text-xs font-semibold text-blue-800">✓ {item.name}</span>)}</div><h3 className="mt-5 font-bold text-slate-800">Educație</h3>{facts?.education.map(item=><p key={item.qualification} className="mt-2 text-sm text-slate-600">{item.qualification}</p>)}</section></div>
      <section className="mt-4 rounded-xl border border-slate-200 p-4"><h3 className="font-bold text-slate-800">Comparare cu cerințele vacanței</h3><div className="mt-3 space-y-2">{facts?.requirements.map((item,index)=><div key={item.requirement_id} className="flex items-center justify-between gap-4 text-sm"><span>{vacancies.find(v=>v.id===vacancyId)?.required_skills[index]??`Cerința ${index+1}`}</span><span className={`rounded-full px-3 py-1 text-xs font-bold ${item.status==="documented"?"bg-emerald-100 text-emerald-800":"bg-amber-100 text-amber-800"}`}>{item.status==="documented"?"Identificat în CV":"Nu a fost identificat"}</span></div>)}</div></section><p className="mt-4 text-xs text-slate-500">Rezultatul este o extragere de fapte, nu o recomandare. Recruiterul verifică dovezile și ia toate deciziile.</p>
    </article>:items.map(item=><article key={item.id} className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <header className="flex items-center justify-between border-b border-slate-100 bg-slate-50 px-5 py-3"><div className="flex items-center gap-2"><span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-800">DEMO CONNECTOR</span><span className="text-xs font-semibold text-slate-600">{sourceLabel[item.source]}</span></div><time className="text-xs text-slate-400">{new Date(item.received_at).toLocaleString("ro-RO")}</time></header>
      <div className="p-5"><p className="text-sm text-slate-500">De la: <span className="font-medium text-slate-800">{item.sender}</span></p><h2 className="mt-2 text-xl font-bold text-slate-900">{item.subject}</h2>
        <div className="mt-4 flex items-center gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4"><div className="grid h-11 w-11 place-items-center rounded-lg bg-red-100 text-xs font-black text-red-700">PDF</div><div><p className="font-semibold text-slate-800">{item.filename}</p><p className="text-xs text-slate-500">Atașament fictiv pentru demonstrație</p></div></div>
        <label className="mt-5 block text-sm font-semibold text-slate-700" htmlFor={`incoming-vacancy-${item.id}`}>Asociază cu o vacanță deschisă</label><select id={`incoming-vacancy-${item.id}`} aria-label="Vacanță pentru CV" value={vacancyId} onChange={e=>onVacancyChange(e.target.value)} className="mt-2 w-full rounded-xl border border-slate-200 p-3"><option value="">Selectează vacanța</option>{vacancies.filter(v=>v.status==="open").map(v=><option key={v.id} value={v.id}>{v.title} · {v.department_name}</option>)}</select>
        <button disabled={!vacancyId||pending} onClick={()=>onProcess(item.id)} className="mt-4 w-full rounded-xl bg-[#e85d5d] px-5 py-3 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50">{pending?"Se procesează…":"Importă CV și creează aplicația"}</button><p className="mt-3 text-xs leading-5 text-slate-500">Prin continuare confirmați informarea privind prelucrarea datelor. Sistemul extrage doar fapte profesionale; nu clasifică și nu respinge candidatul.</p>
      </div></article>)}</div>
    <aside className="h-fit rounded-2xl border border-violet-100 bg-gradient-to-br from-violet-50 to-white p-6 shadow-sm"><h2 className="text-lg font-bold text-violet-950">Ce automatizează demonstrația</h2><ol className="mt-4 space-y-4 text-sm text-slate-600"><li>① Colectează CV-uri din job board, LinkedIn sau pagina Cariere.</li><li>② Salvează CV-ul protejat.</li><li>③ Extrage fapte pentru verificare.</li><li>④ Creează aplicația în „Aplicat”.</li></ol><div className="mt-5 rounded-xl bg-amber-50 p-4 text-sm text-amber-900"><p className="font-bold">Limită demonstrativă</p><p className="mt-1">Conectorii Rabota.md, LinkedIn și e-mail sunt simulați. În producție datele ar veni prin API/webhook autorizat sau printr-o căsuță poștală dedicată.</p></div></aside>
  </div>;
}
