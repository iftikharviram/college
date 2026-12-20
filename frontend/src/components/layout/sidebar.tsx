"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { useQuery } from "@tanstack/react-query"
import { cn } from "@/lib/utils"
import { useAuth } from "@/lib/auth"
import { openAiAssistant } from "@/lib/ai"
import { collegeSettingsApi } from "@/lib/api"
import {
  LayoutDashboard,
  Users,
  GraduationCap,
  BookOpen,
  ClipboardCheck,
  FileSpreadsheet,
  Banknote,
  BarChart3,
  Settings,
  School,
  CalendarClock,
  CalendarPlus,
  BookOpenCheck,
  X,
  KeyRound,
  HeartHandshake,
  Building2,
  UserCog,
  Wallet,
  Sparkles,
  AlertTriangle,
  Trophy,
  Bus,
  TrendingUp,
  Package,
  User,
  Megaphone,
  MessagesSquare,
  Coins,
  CreditCard,
  HandCoins,
  Landmark,
  ArrowLeftRight,
  BadgeCheck,
  Receipt,
  FolderOpen,
  PhoneCall,
  UserPlus,
  LayoutGrid,
  ArrowRightLeft,
  Award,
  FileCheck2,
  IdCard,
  Wrench,
  Library,
  Layers,
  ShieldCheck,
  ScrollText,
  History,
} from "lucide-react"

interface NavItem {
  href: string
  label: string
  icon: typeof LayoutDashboard
  superOnly?: boolean
  perm?: string
  roles?: string[]
}

const navItems: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/notices", label: "Notifications", icon: Megaphone, perm: "view_notice" },
  { href: "/colleges", label: "Colleges", icon: Building2, superOnly: true },
  { href: "/students", label: "Students", icon: Users, perm: "view_student" },
  { href: "/families", label: "Families", icon: HeartHandshake, perm: "view_family" },
  { href: "/teachers", label: "Teachers", icon: GraduationCap, perm: "view_teacher" },
  { href: "/employees", label: "Employees", icon: UserCog, perm: "view_employee" },
  { href: "/accounts", label: "IDs & Passwords", icon: KeyRound, perm: "view_user" },
  { href: "/staff", label: "Staff Accounts", icon: UserCog, perm: "view_user" },
  { href: "/roles", label: "Roles & Permissions", icon: ShieldCheck, perm: "view_role" },
  { href: "/audit", label: "Audit Logs", icon: ScrollText, perm: "view_auditlog" },
  { href: "/login-history", label: "Login History", icon: History, perm: "view_loginhistory" },
  { href: "/departments", label: "Departments", icon: Layers, perm: "view_department" },
  { href: "/classes", label: "Classes", icon: School, perm: "view_class" },
  { href: "/subjects", label: "Subjects", icon: BookOpen, perm: "view_subject" },
  { href: "/homework", label: "Homework", icon: BookOpenCheck, perm: "view_homework" },
  { href: "/attendance", label: "Attendance", icon: ClipboardCheck, perm: "view_attendance" },
  { href: "/timetable", label: "Timetable", icon: CalendarClock, perm: "view_timetable", roles: ["Teacher"] },
  { href: "/exams", label: "Exams", icon: FileSpreadsheet, perm: "view_exam" },
  { href: "/final-results", label: "Final Results", icon: Trophy, perm: "view_finalresult" },
  { href: "/promotions", label: "Promotions", icon: TrendingUp, perm: "view_promotion" },
  { href: "/fees", label: "Fees", icon: Banknote, perm: "view_feeinvoice" },
  { href: "/transport", label: "Transport", icon: Bus, perm: "view_transport" },
  { href: "/inventory", label: "Inventory", icon: Package, perm: "view_inventory" },
  { href: "/finance", label: "Income & Expenses", icon: Wallet, perm: "view_finance" },
  { href: "/reports", label: "Reports", icon: BarChart3 },
  { href: "/risk-alerts", label: "AI Risk Alerts", icon: AlertTriangle, perm: "view_riskalert" },
  { href: "/ai-assistant", label: "AI Assistant", icon: Sparkles, perm: "use_ai_assistant" },
  { href: "/settings", label: "Settings", icon: Settings },
]

/**
 * The teacher's workspace, in daily-workflow order: check the day, teach it,
 * record what happened, then the personal bits (leave, salary, profile).
 * Everything here reads either the teacher's own records or the classes they
 * were actually assigned - never the college's admin or finance controls.
 */
const teacherNavItems: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/timetable", label: "My Timetable", icon: CalendarClock },
  { href: "/my-classes", label: "My Classes & Students", icon: Users },
  { href: "/attendance", label: "Attendance", icon: ClipboardCheck },
  { href: "/lesson-plans", label: "Lesson Planning", icon: BookOpen },
  { href: "/homework", label: "Homework & Assignments", icon: BookOpenCheck },
  { href: "/exams", label: "Examinations & Marks", icon: FileSpreadsheet },
  { href: "/performance", label: "Student Performance", icon: TrendingUp },
  { href: "/announcements", label: "Communication", icon: MessagesSquare },
  { href: "/notices", label: "Notifications", icon: Megaphone },
  { href: "/leave-management", label: "Leave Management", icon: CalendarPlus },
  { href: "/salary", label: "My Salary & Payslips", icon: Banknote },
  { href: "/profile", label: "My Profile", icon: User },
  { href: "/settings", label: "Account Settings", icon: Settings },
]

/**
 * The Accountant's workspace, in money-flow order: collect it (fees, other
 * income), spend it (expenses, payroll), watch where it sits (cash, bank,
 * transactions), then recover and report on it. Every page behind these links
 * writes only what the Accountant's permissions allow and never touches
 * academics, users or platform settings.
 */
const accountantNavItems: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/fees", label: "Fee Management", icon: Banknote },
  { href: "/fees/ledger", label: "Student Fee Accounts", icon: Wallet },
  { href: "/income", label: "Income Management", icon: Coins },
  { href: "/expenses", label: "Expense Management", icon: CreditCard },
  { href: "/payroll", label: "Salary & Payroll", icon: HandCoins },
  { href: "/cash-book", label: "Cash Book", icon: BookOpen },
  { href: "/bank", label: "Bank Management", icon: Landmark },
  { href: "/transactions", label: "Financial Transactions", icon: ArrowLeftRight },
  { href: "/fee-defaulters", label: "Fee Defaulters", icon: AlertTriangle },
  { href: "/approvals", label: "Financial Approvals", icon: BadgeCheck },
  { href: "/financial-reports", label: "Financial Reports", icon: BarChart3 },
  { href: "/vouchers", label: "Vouchers & Receipts", icon: Receipt },
  { href: "/financial-documents", label: "Financial Documents", icon: FolderOpen },
  { href: "/profile", label: "My Profile", icon: User },
]

/**
 * The Principal's workspace, in leadership order: read the college's
 * performance, walk the people (students, teachers, staff), oversee the
 * teaching operation (attendance, lesson plans, homework, exams, results,
 * report cards), decide what is waiting for a signature (promotions,
 * transfers, admissions), then the money in summary form and the approvals.
 *
 * Every link is a page the Principal's 70 permissions actually open: the
 * academic and money screens are read-only (writes stay with the teachers,
 * exam desk and accountant) while the approval queues are theirs to decide.
 */
const principalNavItems: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/students", label: "Students", icon: Users },
  { href: "/teachers", label: "Teachers", icon: GraduationCap },
  { href: "/employees", label: "Staff & Payroll", icon: UserCog },
  { href: "/attendance-overview", label: "Attendance Overview", icon: ClipboardCheck },
  { href: "/lesson-plans", label: "Lesson Plans", icon: BookOpen },
  { href: "/homework", label: "Homework", icon: BookOpenCheck },
  { href: "/exams", label: "Examinations", icon: FileSpreadsheet },
  { href: "/final-results", label: "Final Results", icon: Trophy },
  { href: "/report-cards", label: "Report Cards", icon: FileCheck2 },
  { href: "/promotions", label: "Promotions", icon: TrendingUp },
  { href: "/transfers", label: "Transfers", icon: ArrowRightLeft },
  { href: "/admissions", label: "Admissions", icon: UserPlus },
  { href: "/fees", label: "Fee Overview", icon: Banknote },
  { href: "/approvals", label: "Financial Approvals", icon: BadgeCheck },
  { href: "/financial-reports", label: "Financial Reports", icon: BarChart3 },
  { href: "/risk-alerts", label: "AI Risk Alerts", icon: AlertTriangle },
  { href: "/notices", label: "Notifications", icon: Megaphone },
  { href: "/profile", label: "My Profile", icon: User },
]

/**
 * The Registrar's workspace, in admission-lifecycle order: pull the day's
 * work from the dashboard, work inquiries into applications, admit students
 * and keep their records, place them in sections, verify their documents and
 * issue IDs, then handle the exits (transfers, leaving certificates) and
 * report on all of it. Every page writes only what the Registrar's 38
 * permissions grant - promotions and withdrawals are submit-only, and money,
 * salaries, users and settings stay out of reach entirely.
 */
const registrarNavItems: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/admission-inquiries", label: "Admission Inquiries", icon: PhoneCall },
  { href: "/admissions", label: "New Student Admission", icon: UserPlus },
  { href: "/students", label: "Student Records", icon: Users },
  { href: "/parents", label: "Parent & Guardian Management", icon: HeartHandshake },
  { href: "/allocations", label: "Class & Section Allocation", icon: LayoutGrid },
  { href: "/promotions", label: "Student Promotion", icon: TrendingUp },
  { href: "/transfers", label: "Student Transfers", icon: ArrowRightLeft },
  { href: "/leaving-certificates", label: "Leaving Certificates", icon: Award },
  { href: "/student-documents", label: "Student Documents", icon: FileCheck2 },
  { href: "/id-cards", label: "Student ID Cards", icon: IdCard },
  { href: "/attendance-overview", label: "Attendance Overview", icon: ClipboardCheck },
  { href: "/admission-fees", label: "Admission Fee Status", icon: Banknote },
  { href: "/registrar-reports", label: "Admission Reports", icon: BarChart3 },
  { href: "/notices", label: "Notifications", icon: Megaphone },
  { href: "/profile", label: "My Profile", icon: User },
]

/**
 * The Examination Controller's workspace, in exam-pipeline order: plan the
 * exams and their date sheet, watch marks come in, verify the award sheets,
 * compile and approve the results, tune the grading scale, then print the
 * report cards and reports. Money, users, settings, promotions and
 * admissions stay out of reach - those links simply are not here.
 */
const examinerNavItems: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/exams", label: "Examinations", icon: FileSpreadsheet },
  { href: "/date-sheet", label: "Date Sheet", icon: CalendarClock },
  { href: "/marks-monitor", label: "Marks Monitoring", icon: ClipboardCheck },
  { href: "/award-sheets", label: "Award Sheets", icon: FileCheck2 },
  { href: "/result-compilation", label: "Result Compilation", icon: Award },
  { href: "/result-approval", label: "Result Approval", icon: BadgeCheck },
  { href: "/grading-policies", label: "Grading Policies", icon: BookOpen },
  { href: "/final-results", label: "Final Results", icon: Trophy },
  { href: "/report-cards", label: "Report Cards", icon: GraduationCap },
  { href: "/reports", label: "Exam Reports", icon: BarChart3 },
  { href: "/notices", label: "Notices", icon: Megaphone },
  { href: "/profile", label: "My Profile", icon: User },
]

/**
 * The Receptionist's workspace, in front-desk order: greet and log who is at
 * the door, keep the phone and appointment book, take parent questions, pull
 * up any student's details on demand, and work the admission-inquiry front
 * door. Notices and announcements are read-only here; money, users, settings,
 * promotions, approvals and exams simply are not in this list.
 */
const receptionistNavItems: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/front-desk", label: "Front Desk (Visitors)", icon: Building2 },
  { href: "/phone-calls", label: "Phone Calls", icon: PhoneCall },
  { href: "/appointments", label: "Appointments", icon: CalendarClock },
  { href: "/admission-inquiries", label: "Admission Inquiries", icon: UserPlus },
  { href: "/parent-inquiries", label: "Parent Inquiries", icon: HeartHandshake },
  { href: "/student-search", label: "Student Search", icon: Users },
  { href: "/notices", label: "Notices", icon: Megaphone },
  { href: "/announcements", label: "Announcements", icon: MessagesSquare },
  { href: "/profile", label: "My Profile", icon: User },
]

/**
 * The Transport Manager's workspace, in fleet order: keep the routes, stops
 * and vehicles moving, staff them with drivers, book the upkeep, mark the
 * daily bus sheet, and watch who rides and what the ride earns. Notices are
 * read-only here; money, users, settings, promotions, approvals and exams
 * simply are not in this list.
 */
const transportManagerNavItems: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/transport", label: "Fleet (Routes & Vehicles)", icon: Bus },
  { href: "/transport/drivers", label: "Drivers", icon: IdCard },
  { href: "/transport/maintenance", label: "Maintenance", icon: Wrench },
  { href: "/transport/attendance", label: "Bus Attendance", icon: ClipboardCheck },
  { href: "/transport/fees", label: "Transport Fees", icon: Banknote },
  { href: "/notices", label: "Notices", icon: Megaphone },
  { href: "/profile", label: "My Profile", icon: User },
]

/**
 * The Librarian's workspace, in shelf order: keep the catalog and its
 * categories, work the issue-and-return desk, chase what is overdue and
 * settle the fine book. Notices and announcements are read-only here; money
 * collection, users, settings, promotions, approvals and exams simply are
 * not in this list.
 */
const librarianNavItems: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/library", label: "Book Catalog", icon: Library },
  { href: "/library/issue", label: "Issue & Returns", icon: BookOpenCheck },
  { href: "/library/overdue", label: "Overdue Books", icon: AlertTriangle },
  { href: "/library/fines", label: "Fines", icon: HandCoins },
  { href: "/notices", label: "Notices", icon: Megaphone },
  { href: "/announcements", label: "Announcements", icon: MessagesSquare },
  { href: "/profile", label: "My Profile", icon: User },
]

/**
 * The Platform Super Admin's workspace, in business order: watch the whole
 * platform from the dashboard, manage the tenants (and suspend the ones who
 * don't pay), set the price list and each college's subscription, run the
 * monthly billing and record the money, staff the platform itself, then work
 * the support desk. No college-owned pages appear here - this layer bills and
 * suspends colleges, it never edits their academic data.
 */
const platformNavItems: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/colleges", label: "Tenants (Colleges)", icon: Building2 },
  { href: "/platform/subscriptions", label: "Plans & Subscriptions", icon: BadgeCheck },
  { href: "/platform/billing", label: "Billing (Invoices)", icon: Receipt },
  { href: "/platform/payments", label: "Payments", icon: Banknote },
  { href: "/platform/users", label: "Platform Users", icon: UserCog },
  { href: "/platform/support", label: "Support Tickets", icon: MessagesSquare },
  { href: "/profile", label: "My Profile", icon: User },
]

interface SidebarProps {
  open: boolean
  onClose: () => void
}

export function Sidebar({ open, onClose }: SidebarProps) {
  const pathname = usePathname()
  const { user } = useAuth()
  const isSuperAdmin = !!user && user.is_superuser
  // Platform superadmin only: a college-scoped superuser is that college's own
  // admin and must not see the Colleges module.
  const isPlatformSuper = isSuperAdmin && !user?.college_id
  // Staff roles run the college; students, parents and families only ever see
  // their own records (the Accountant, Principal, Registrar and Examiner are
  // staff too).
  const staffRoles = ["Admin", "Teacher", "Accountant", "Principal", "Registrar", "Examiner", "Receptionist", "Transport Manager", "Librarian"]
  const isFinanceRole = !!user && !user.is_superuser && (user.role?.name === "Accountant" || user.role?.name === "Principal")
  const isRegistrar = !!user && !user.is_superuser && user.role?.name === "Registrar"
  const isExaminer = !!user && !user.is_superuser && user.role?.name === "Examiner"
  const isReceptionist = !!user && !user.is_superuser && user.role?.name === "Receptionist"
  const isTransportManager = !!user && !user.is_superuser && user.role?.name === "Transport Manager"
  const isLibrarian = !!user && !user.is_superuser && user.role?.name === "Librarian"
  const isStudentOrParent = !!user && !user.is_superuser && !staffRoles.includes(user.role?.name ?? "")
  const isStudent = isStudentOrParent && user?.role?.name === "Student"
  const isTeacher = !!user && !user.is_superuser && user.role?.name === "Teacher"
  // Union of every assigned role's permissions (multi-role staff see the
  // merged menu) - the same set the backend enforces.
  const unionPermissions = user?.permissions ?? user?.role?.permissions ?? []
  const hasPerm = (perm?: string) =>
    !perm || isSuperAdmin || unionPermissions.some((p) => p.codename === perm)
  const hasRole = (roles?: string[]) =>
    !roles || (!isSuperAdmin && roles.includes(user?.role?.name ?? ""))

  // Students only ever see their own records: profile, homework, leave,
  // attendance, results, timetable and fees - plus the college-wide
  // notifications, which they read but never write. Fees are visible by
  // default; the college can opt out in Settings, and until we hear otherwise
  // we assume on.
  const { data: portal } = useQuery({
    queryKey: ["college-settings", "student-portal"],
    queryFn: () => collegeSettingsApi.studentPortal().then((r) => r.data as { show_fees_to_students: boolean }),
    enabled: isStudent,
    staleTime: 60_000,
  })
  const showFees = portal ? portal.show_fees_to_students : true

  const items: NavItem[] = isPlatformSuper
    ? platformNavItems
    : isStudent
      ? [
        { href: "/profile", label: "My Profile", icon: User },
        { href: "/notices", label: "Notifications", icon: Megaphone },
        { href: "/homework", label: "My Homework", icon: BookOpenCheck },
        { href: "/attendance/leave", label: "Apply Leave", icon: CalendarPlus },
        { href: "/attendance", label: "My Attendance", icon: ClipboardCheck },
        { href: "/myexams", label: "My Results", icon: FileSpreadsheet },
        { href: "/timetable", label: "My Timetable", icon: CalendarClock },
        ...(showFees ? [{ href: "/fees", label: "My Fees", icon: Banknote }] : []),
      ]
    : isStudentOrParent
      ? [
          // The family portal mirrors the student portal's eight entries -
          // only the data behind them widens from "me" to "my children".
          { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
          { href: "/profile", label: "My Profile", icon: User },
          { href: "/notices", label: "Notifications", icon: Megaphone },
          { href: "/homework", label: "My Homework", icon: BookOpenCheck },
          { href: "/attendance/leave", label: "Apply Leave", icon: CalendarPlus },
          { href: "/attendance", label: "My Attendance", icon: ClipboardCheck },
          { href: "/myexams", label: "My Results", icon: FileSpreadsheet },
          { href: "/timetable", label: "My Timetable", icon: CalendarClock },
          { href: "/fees", label: "My Fees", icon: Banknote },
          ...(hasPerm("view_ownriskalert") ? [{ href: "/risk-alerts", label: "My Child's Alerts", icon: AlertTriangle }] : []),
          { href: "/settings", label: "Settings", icon: Settings },
        ]
    : isExaminer
      ? examinerNavItems
      : isReceptionist
        ? receptionistNavItems
        : isTransportManager
          ? transportManagerNavItems
        : isLibrarian
          ? librarianNavItems
        : isRegistrar
        ? registrarNavItems
        : isFinanceRole
          ? user?.role?.name === "Principal"
            ? principalNavItems
            : accountantNavItems
          : isTeacher
            ? teacherNavItems
            : navItems.filter(
                (item) =>
                  (!item.superOnly || isPlatformSuper) &&
                  (hasPerm(item.perm) || hasRole(item.roles))
              )

  const hasExactMatch = items.some((item) => item.href === pathname)

  return (
    <>
      {open && <div className="fixed inset-0 bg-black/50 z-40 lg:hidden" onClick={onClose} />}
      <aside
        className={cn(
          "fixed top-0 left-0 z-50 h-full w-64 bg-white border-r border-gray-200 flex flex-col transform transition-transform duration-200 lg:translate-x-0 lg:static lg:z-auto",
          open ? "translate-x-0" : "-translate-x-full"
        )}
      >
        <div className="flex items-center justify-between px-6 py-4 border-b shrink-0">
          <Link href={isStudent ? "/profile" : "/dashboard"} className="flex items-center gap-2" onClick={onClose}>
            <School className="w-6 h-6 text-blue-600" />
            <span className="font-bold text-lg">CMS</span>
          </Link>
          <button onClick={onClose} className="p-1 rounded-lg hover:bg-gray-100 lg:hidden cursor-pointer">
            <X className="w-5 h-5" />
          </button>
        </div>
        <nav className="flex-1 min-h-0 overflow-y-auto overscroll-contain p-4 space-y-1">
          {items.map((item) => {
            // `/attendance/leave` also starts with `/attendance`, so when an
            // item matches exactly only that one lights up.
            const active = hasExactMatch ? pathname === item.href : pathname.startsWith(item.href)
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={(event) => {
                  if (item.href === "/ai-assistant") {
                    event.preventDefault()
                    openAiAssistant()
                  }
                  onClose()
                }}
                className={cn(
                  "flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors",
                  active
                    ? "bg-blue-50 text-blue-700"
                    : "text-gray-600 hover:bg-gray-50 hover:text-gray-900"
                )}
              >
                <item.icon className="w-5 h-5 shrink-0" />
                {item.label}
              </Link>
            )
          })}
        </nav>
      </aside>
    </>
  )
}
