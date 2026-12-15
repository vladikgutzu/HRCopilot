import { createContext, useContext, useMemo, useState, type ReactNode } from "react";
import { translations, type Locale } from "./translations";

const LocaleContext = createContext<{ locale: Locale; setLocale: (locale: Locale) => void; t: (typeof translations)[Locale] } | null>(null);
export function LocaleProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>(() => localStorage.getItem("hr-locale") === "en" ? "en" : "ro");
  const value = useMemo(() => ({ locale, setLocale: (next: Locale) => { localStorage.setItem("hr-locale", next); setLocaleState(next); }, t: translations[locale] }), [locale]);
  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}
// eslint-disable-next-line react-refresh/only-export-components
export function useLocale() {
  const context = useContext(LocaleContext);
  if (!context) throw new Error("useLocale must be used inside LocaleProvider");
  return context;
}
