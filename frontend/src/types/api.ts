export type UserRole = "admin" | "manager" | "employee";
export interface UserSummary { id: string; email: string; role: UserRole; employee_id: string | null; active: boolean; }
export interface DashboardSummary { role: UserRole; active_staff: number; department_count: number; employee_name: string | null; own_title: string | null; active_vacancies:number; applications:number; pending_leave:number; upcoming_absences:number; open_offboardings:number; overdue_tasks:number; }
export interface Employee { id: string; name: string; work_email: string; department_id: string; title: string; status: "active" | "offboarding" | "inactive"; start_date: string; end_date: string | null; }
export interface EmployeePage { items: Employee[]; total: number; page: number; page_size: number; }
export interface ApiErrorBody { code: string; message: string; details: unknown; }
export interface LeaveType { id:string; name:string; consumes_balance:boolean; }
export interface LeaveRequest { id:string; employee_id:string; type_id:string; start_date:string; end_date:string; chargeable_days:number; status:"pending"|"approved"|"rejected"|"cancelled"; note:string|null; cancellation_requested:boolean; employee_name:string; employee_email:string; employee_title:string; department_name:string; leave_type_name:string; decision_reason:string|null; coverage_override_reason:string|null; created_at:string; }
export interface LeavePage { items:LeaveRequest[]; total:number; }
export type LeaveBlockingReason = "overlapping_leave" | "insufficient_balance";
export interface LeavePreview { chargeable_days:number; overlap:boolean; remaining_balance:number; projected_balance:number; coverage_warning:boolean; blocking_reasons:LeaveBlockingReason[]; }
export interface Department { id:string; name:string; min_available:number; }
export interface DepartmentPage { items:Department[]; total:number; page:number; page_size:number; }
export type VacancyStatus = "draft"|"open"|"closed";
export interface Vacancy { id:string; department_id:string; department_name:string; owner_id:string; title:string; responsibilities:string[]; required_skills:string[]; optional_skills:string[]; employment_type:string; work_format:string; location:string; description:string; status:VacancyStatus; created_at:string; }
export interface Candidate { id:string; name:string; contact_email:string; cv_filename:string|null; professional_facts:Record<string,unknown>; created_at:string; }
export interface IncomingCV { id:string; source:"email_demo"|"rabota_md_demo"|"linkedin_demo"; sender:string; subject:string; filename:string; received_at:string; status:"unprocessed"; }
export interface ProcessIncomingResult { candidate:Candidate; application:RecruitmentApplication; ai_mode:"mock"|"live"; extracted_fact_count:number; }
export type ApplicationStage = "applied"|"screening"|"interview"|"offer"|"hired"|"rejected"|"withdrawn";
export interface RecruitmentApplication { id:string; candidate_id:string; candidate_name:string; vacancy_id:string; vacancy_title:string; stage:ApplicationStage; notes:string|null; hired_employee_id:string|null; created_at:string; }
export interface OnboardingTask { id:string; employee_id:string; application_id:string; title:string; status:"open"|"done"; }
export type WorkflowTaskStatus = "todo"|"in_progress"|"done"|"waived";
export interface WorkflowTask { id:string; assignee_id:string; assignee_email:string; title:string; due_date:string; mandatory:boolean; security_task:boolean; status:WorkflowTaskStatus; waiver_reason:string|null; notes:string|null; }
export interface Offboarding { id:string; employee_id:string; employee_name:string; employee_title:string; department_name:string; last_working_day:string; restricted_reason:string|null; status:"open"|"completed"|"cancelled"; created_at:string; tasks:WorkflowTask[]; }
export interface AIStatus { mode:"mock"|"live"; live_configured:boolean; }
export interface AIChatResponse { conversation_id:string; mode:"mock"|"live"; content:string; tool_calls:string[]; }
export interface CVFacts { skills:{name:string;evidence:string}[]; experience:{title:string;employer:string;period:string;evidence:string}[]; education:{qualification:string;evidence:string}[]; requirements:{requirement_id:string;status:"documented"|"not_documented"|"unclear";evidence:string|null}[]; uncertainties:string[]; }
export interface Notification { id:string; type:string; message_key:string; entity_type:string; entity_id:string; read_at:string|null; created_at:string; }
export interface AuditEvent { id:string; actor_id:string|null; action:string; entity_type:string; entity_id:string|null; safe_metadata:Record<string,unknown>; timestamp:string; }
