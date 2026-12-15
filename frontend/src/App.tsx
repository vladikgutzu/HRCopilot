import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { useCurrentUser } from "./features/auth/useCurrentUser";
import { DashboardPage } from "./pages/DashboardPage";
import { EmployeesPage } from "./pages/EmployeesPage";
import { LoginPage } from "./pages/LoginPage";
import { LeavePage } from "./pages/LeavePage";
import { RecruitmentPage } from "./pages/RecruitmentPage";
import { OffboardingPage } from "./pages/OffboardingPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { AuditPage } from "./pages/AuditPage";

export function App() {
  const currentUser = useCurrentUser();
  if (currentUser.isLoading) return <div role="status" className="flex min-h-screen items-center justify-center bg-slate-50 text-slate-600">Loading…</div>;
  if (!currentUser.data) return <LoginPage />;
  return <AppShell user={currentUser.data}><Routes><Route path="/dashboard" element={<DashboardPage/>}/><Route path="/employees" element={<EmployeesPage/>}/><Route path="/leave" element={<LeavePage role={currentUser.data.role}/>}/><Route path="/recruitment" element={currentUser.data.role === "employee" ? <Navigate to="/dashboard" replace/> : <RecruitmentPage/>}/><Route path="/offboarding" element={currentUser.data.role === "employee" ? <Navigate to="/dashboard" replace/> : <OffboardingPage role={currentUser.data.role}/>}/><Route path="/notifications" element={<NotificationsPage/>}/><Route path="/audit" element={currentUser.data.role === "admin" ? <AuditPage/> : <Navigate to="/dashboard" replace/>}/><Route path="*" element={<Navigate to="/dashboard" replace/>}/></Routes></AppShell>;
}

