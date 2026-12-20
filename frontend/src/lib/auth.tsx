"use client"

import { createContext, useContext, useEffect, useState, useCallback, useMemo } from "react"
import { useRouter } from "next/navigation"
import { authApi } from "./api"
import type { User, Role } from "./types"

interface AuthContextType {
  user: User | null
  loading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  isAuthenticated: boolean
  /** Re-fetch /auth/me (e.g. after a password change clears the lock). */
  fetchUser: () => Promise<User | null>
  /** Every role the login holds (primary first). */
  roles: Role[]
  /** The role currently driving the portal/sidebar (chosen on /select-role). */
  activeRole: Role | null
  /** Pick which of the assigned roles drives the portal (multi-role staff). */
  setActiveRole: (roleId: number) => void
}

const AuthContext = createContext<AuthContextType>({
  user: null,
  loading: true,
  login: async () => {},
  logout: () => {},
  isAuthenticated: false,
  fetchUser: async () => null,
  roles: [],
  activeRole: null,
  setActiveRole: () => {},
})

const ACTIVE_ROLE_KEY = "active_role_id"

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [rawUser, setRawUser] = useState<User | null>(null)
  const [activeRoleId, setActiveRoleId] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)
  const router = useRouter()

  const fetchUser = useCallback(async () => {
    const res = await authApi.me()
    setRawUser(res.data)
    return res.data as User
  }, [])

  useEffect(() => {
    let cancelled = false
    Promise.resolve(localStorage.getItem(ACTIVE_ROLE_KEY))
      .then(stored => {
        if (stored) setActiveRoleId(Number(stored))
        return localStorage.getItem("access_token")
      })
      .then(token => {
        if (!token) return
        return authApi.me()
          .then(res => {
            if (!cancelled) setRawUser(res.data)
          })
          .catch(() => {
            localStorage.removeItem("access_token")
            localStorage.removeItem("refresh_token")
          })
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => { cancelled = true }
  }, [])

  const roles: Role[] = useMemo(() => {
    if (!rawUser) return []
    if (rawUser.roles?.length) return rawUser.roles
    return rawUser.role ? [rawUser.role] : []
  }, [rawUser])

  const activeRole: Role | null = useMemo(() => {
    if (!rawUser) return null
    return roles.find(r => r.id === activeRoleId) ?? rawUser.role ?? roles[0] ?? null
  }, [rawUser, roles, activeRoleId])

  // Present the ACTIVE role as `user.role` so every existing portal/sidebar
  // branch follows the chosen portal, while `user.permissions` keeps the
  // union of all assigned roles (the backend enforces that same union).
  const user: User | null = useMemo(() => {
    if (!rawUser) return null
    if (!activeRole || activeRole.id === rawUser.role?.id) return rawUser
    return { ...rawUser, role: activeRole }
  }, [rawUser, activeRole])

  const setActiveRole = useCallback((roleId: number) => {
    setActiveRoleId(roleId)
    localStorage.setItem(ACTIVE_ROLE_KEY, String(roleId))
  }, [])

  const login = async (username: string, password: string) => {
    const res = await authApi.login({ username, password })
    localStorage.setItem("access_token", res.data.access_token)
    localStorage.setItem("refresh_token", res.data.refresh_token)
    // Fresh login = fresh portal choice.
    localStorage.removeItem(ACTIVE_ROLE_KEY)
    setActiveRoleId(null)
    const me = await fetchUser()
    // Temporary password: ONLY the change-password screen may open.
    if (me?.must_change_password) {
      router.push("/change-password")
      return
    }
    const myRoles = me?.roles?.length ? me.roles : me?.role ? [me.role] : []
    // Several roles = pick which portal to enter first.
    if (myRoles.length > 1) {
      router.push("/select-role")
      return
    }
    // Students have no dashboard - drop them straight on their own profile.
    const isStudent = !!me && !me.is_superuser && me.role?.name === "Student"
    router.push(isStudent ? "/profile" : "/dashboard")
  }

  const logout = () => {
    localStorage.removeItem("access_token")
    localStorage.removeItem("refresh_token")
    localStorage.removeItem(ACTIVE_ROLE_KEY)
    setRawUser(null)
    setActiveRoleId(null)
    router.push("/login")
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        logout,
        isAuthenticated: !!user,
        fetchUser,
        roles,
        activeRole,
        setActiveRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)

/** Roles that run the college rather than consume their own records. */
const STAFF_ROLES = [
  "Admin",
  "Teacher",
  "Accountant",
  "Principal",
  "Registrar",
  "Examiner",
  "Receptionist",
  "Transport Manager",
  "Librarian",
]

/** Role/permission helpers shared by dashboard pages. */
export function usePermission() {
  const { user, roles, activeRole } = useAuth()
  // The ACTIVE role drives portal routing; fall back to the primary role.
  const roleName = activeRole?.name ?? user?.role?.name ?? ""
  const allRoleNames = roles.map(r => r.name)
  const isSuper = !!user?.is_superuser
  // Platform (college-less) superadmin: the only account that may see the
  // Colleges module. A college-scoped superuser (is_superuser but a college_id)
  // is just that college's admin and must not manage colleges.
  const isPlatformSuper = isSuper && !user?.college_id
  // Students, parents and families only ever see their own records. The
  // Accountant and Principal are staff too - they get the finance workspace.
  const isSelfService = !!user && !isSuper && !STAFF_ROLES.includes(roleName)
  // Union of EVERY assigned role's permissions (a Teacher who is also Exam
  // Officer sees both toolsets) - matches what the backend enforces.
  const unionPermissions = user?.permissions ?? user?.role?.permissions ?? []
  return {
    user,
    roleName,
    /** Names of every role this login holds (for multi-role checks). */
    allRoleNames,
    isSuper,
    isPlatformSuper,
    isSelfService,
    isStudent: roleName === "Student",
    isParent: roleName === "Parent",
    /** Runs the money workspace (writes what their permissions allow). */
    isAccountant: roleName === "Accountant",
    /** Read-only financial overview + approvals by default. */
    isPrincipal: roleName === "Principal",
    /** Runs the admission lifecycle: inquiries, admissions, records, exits. */
    isRegistrar: roleName === "Registrar",
    /** Runs the examination desk: date sheets, marks, results, report cards. */
    isExaminer: roleName === "Examiner",
    /** Runs the front desk: visitors, calls, appointments, parent inquiries. */
    isReceptionist: roleName === "Receptionist",
    /** Runs the fleet: routes, vehicles, drivers, allocations, maintenance, bus attendance. */
    isTransportManager: roleName === "Transport Manager",
    /** Runs the library: catalog and categories, issuing and returns, overdue, fines. */
    isLibrarian: roleName === "Librarian",
    /** Either half of the finance workspace. */
    isFinanceRole: roleName === "Accountant" || roleName === "Principal",
    isStaff: !isSelfService,
    can: (codename: string) => isSuper || unionPermissions.some((p) => p.codename === codename),
  }
}
