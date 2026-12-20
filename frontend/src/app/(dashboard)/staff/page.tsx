"use client"

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { usersApi, rolesApi, departmentsApi } from "@/lib/api"
import { Card, CardContent } from "@/components/ui/card"
import Button from "@/components/ui/button"
import Input from "@/components/ui/input"
import Select from "@/components/ui/select"
import { Modal } from "@/components/ui/modal"
import { Spinner } from "@/components/ui/spinner"
import { Badge } from "@/components/ui/badge"
import { apiErrorMessage } from "@/lib/utils"
import { usePermission } from "@/lib/auth"
import type { User, Role, Department } from "@/lib/types"
import {
  UserPlus,
  Search,
  Users,
  KeyRound,
  ShieldCheck,
  ShieldOff,
  Copy,
  Check,
  Trash2,
  RefreshCw,
  Pencil,
} from "lucide-react"
import { toast } from "sonner"
import { PermissionGate } from "@/components/permission-gate"

const emptyForm = {
  first_name: "",
  last_name: "",
  employee_id: "",
  email: "",
  phone: "",
  role_id: "",
  extra_role_ids: [] as string[],
  department_id: "",
  username: "",
  designation: "",
  is_active: "true",
}

/**
 * Extra-role chip picker, shared by the create and edit forms. The PRIMARY
 * role is chosen in the Select above; these chips add/remove further roles.
 * A selected chip stays visible (highlighted) so it can be clicked again to
 * be taken back.
 */
function RoleChips({
  roles,
  selected,
  onToggle,
}: {
  roles: Role[]
  selected: string[]
  onToggle: (roleId: string) => void
}) {
  if (roles.length === 0) return null
  return (
    <div className="flex flex-wrap gap-2">
      {roles.map(r => {
        const active = selected.includes(String(r.id))
        return (
          <button
            key={r.id}
            type="button"
            aria-pressed={active}
            onClick={() => onToggle(String(r.id))}
            className={`px-3 py-1.5 rounded-full text-xs border transition-colors cursor-pointer ${
              active
                ? "bg-indigo-600 text-white border-indigo-600"
                : "bg-white text-gray-600 border-gray-300 hover:border-indigo-400"
            }`}
          >
            {r.name}
            {!r.is_system && " (custom)"}
          </button>
        )
      })}
    </div>
  )
}

function StatusBadge({ active, mustChange }: { active: boolean; mustChange?: boolean }) {
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs">
      <span className={`w-1.5 h-1.5 rounded-full ${active ? "bg-green-500" : "bg-red-400"}`} />
      <span className={active ? "bg-green-50 text-green-600" : "bg-red-50 text-red-500"}>
        {active ? "Active" : "Deactivated"}
      </span>
      {mustChange && (
        <span className="ml-1 bg-yellow-50 text-yellow-700 px-1.5 py-0.5 rounded-full">Temp password</span>
      )}
    </span>
  )
}

function StaffPageInner() {
  const queryClient = useQueryClient()
  const { can, user: me } = usePermission()

  const [search, setSearch] = useState("")
  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm] = useState(emptyForm)
  /** Created/reset credentials - shown exactly once. */
  const [credentials, setCredentials] = useState<{ username: string; password: string } | null>(null)
  const [copied, setCopied] = useState(false)

  const { data: users, isLoading, isFetching } = useQuery({
    queryKey: ["staff-users", search],
    queryFn: () => usersApi.list({ limit: 500, search: search || undefined }).then(r => r.data as User[]),
    // Keep the previous rows while a keystroke's request is in flight - without
    // this the query key changes on EVERY character, the fresh key has no cached
    // data, and `isLoading` would swap the whole page (search box included) for
    // a spinner, dropping focus after each letter.
    placeholderData: previous => previous,
  })

  const { data: roles } = useQuery({
    queryKey: ["roles"],
    queryFn: () => rolesApi.list({ limit: 200 }).then(r => r.data as Role[]),
  })

  const { data: departments } = useQuery({
    queryKey: ["departments"],
    queryFn: () => departmentsApi.list().then(r => r.data as Department[]),
  })

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["staff-users"] })

  const createMutation = useMutation({
    mutationFn: (payload: unknown) => usersApi.create(payload),
    onSuccess: res => {
      const data = res.data as User & { temporary_password?: string | null }
      invalidate()
      setShowCreate(false)
      setForm(emptyForm)
      if (data.temporary_password) {
        setCredentials({ username: data.username, password: data.temporary_password })
        setCopied(false)
      }
      toast.success("Staff account created")
    },
    onError: err => toast.error(apiErrorMessage(err, "Failed to create account")),
  })

  const toggleMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: number; is_active: boolean }) =>
      usersApi.update(id, { is_active }),
    onSuccess: (_res, vars) => {
      invalidate()
      toast.success(vars.is_active ? "Account activated" : "Account deactivated - access revoked immediately")
    },
    onError: err => toast.error(apiErrorMessage(err, "Failed")),
  })

  const resetMutation = useMutation({
    mutationFn: (id: number) => usersApi.resetPassword(id),
    onSuccess: res => {
      const data = res.data as { username: string; password: string }
      invalidate()
      setCredentials({ username: data.username, password: data.password })
      setCopied(false)
      toast.success("Password reset - the account must change it on next login")
    },
    onError: err => toast.error(apiErrorMessage(err, "Failed to reset password")),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => usersApi.remove(id),
    onSuccess: () => {
      invalidate()
      toast.success("Account deleted")
    },
    onError: err => toast.error(apiErrorMessage(err, "Failed to delete account")),
  })

  /** Account whose profile/roles are being edited - null = modal closed. */
  const [editTarget, setEditTarget] = useState<User | null>(null)
  const [editForm, setEditForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    role_id: "",
    extra_role_ids: [] as string[],
    must_change_password: false,
  })

  const editMutation = useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: Record<string, unknown> }) =>
      usersApi.update(id, payload),
    onSuccess: () => {
      invalidate()
      setEditTarget(null)
      toast.success("Account updated - the new roles apply from the person's next request")
    },
    onError: err => toast.error(apiErrorMessage(err, "Failed to update account")),
  })

  function openEdit(u: User) {
    const primary = u.roles?.length ? u.roles[0] : u.role
    setEditTarget(u)
    setEditForm({
      first_name: u.first_name,
      last_name: u.last_name,
      email: u.email,
      phone: u.phone ?? "",
      // roles come back primary-first, so entry 0 is the portal role.
      role_id: primary ? String(primary.id) : "",
      extra_role_ids: (u.roles ?? []).slice(1).map(r => String(r.id)),
      must_change_password: !!u.must_change_password,
    })
  }

  function submitEdit(e: React.FormEvent) {
    e.preventDefault()
    if (!editTarget) return
    // Primary first, then the extras - the API treats entry 0 as the primary.
    const roleIds = [
      ...(editForm.role_id ? [Number(editForm.role_id)] : []),
      ...editForm.extra_role_ids.map(Number).filter(id => id !== Number(editForm.role_id)),
    ]
    editMutation.mutate({
      id: editTarget.id,
      payload: {
        first_name: editForm.first_name.trim(),
        last_name: editForm.last_name.trim(),
        email: editForm.email.trim(),
        phone: editForm.phone.trim() || null,
        role_ids: roleIds,
        must_change_password: editForm.must_change_password,
      },
    })
  }

  const filtered = users || []

  function submit(e: React.FormEvent) {
    e.preventDefault()
    // Primary role first, then any extra roles (multi-role staff).
    const roleIds = [
      ...(form.role_id ? [Number(form.role_id)] : []),
      ...form.extra_role_ids.map(Number).filter(id => id !== Number(form.role_id)),
    ]
    const createStaff = !!form.employee_id.trim()
    const payload: Record<string, unknown> = {
      email: form.email.trim(),
      username: form.username.trim(),
      first_name: form.first_name.trim(),
      last_name: form.last_name.trim(),
      phone: form.phone.trim() || null,
      role_ids: roleIds,
      is_active: form.is_active === "true",
      password: "", // server generates the temporary password
    }
    if (createStaff) {
      payload.create_staff_record = true
      payload.employee_id = form.employee_id.trim()
      payload.designation = form.designation.trim() || null
      if (form.department_id) payload.department_id = Number(form.department_id)
    }
    createMutation.mutate(payload)
  }

  // Only the FIRST load blanks the page. Once rows are in hand a search
  // keystroke must never unmount the header - that would drop focus from the
  // search box after every letter.
  if (isLoading && !users) return <Spinner />

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Staff Management</h1>
          <p className="text-sm text-gray-500">User accounts, roles and login credentials for your college.</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <Input
              placeholder="Search name, username or email..."
              value={search}
              onChange={e => setSearch(e.target.value)}
              className="w-64 pl-9"
            />
            {isFetching && !!users && (
              <RefreshCw className="w-3.5 h-3.5 absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 animate-spin" />
            )}
          </div>
          {can("create_user") && (
            <Button onClick={() => { setForm(emptyForm); setShowCreate(true) }}>
              <UserPlus className="w-4 h-4 mr-2" /> Create New Account
            </Button>
          )}
        </div>
      </div>

      {filtered.length === 0 && (
        <Card>
          <CardContent className="py-12 text-center text-gray-500">
            <Users className="w-10 h-10 mx-auto text-gray-300 mb-3" />
            <p className="text-sm">No accounts found. Create one to give a staff member login access.</p>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b bg-gray-50 text-left text-xs uppercase text-gray-500">
                  <th className="px-4 py-3">Staff member</th>
                  <th className="px-4 py-3">Username</th>
                  <th className="px-4 py-3">Roles</th>
                  <th className="px-4 py-3">Staff record</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(u => {
                  const roleNames = (u.roles?.length ? u.roles : u.role ? [u.role] : []).map(r => r.name)
                  return (
                    <tr key={u.id} className="border-b last:border-0 hover:bg-gray-50">
                      <td className="px-4 py-3">
                        <div className="font-medium">{u.first_name} {u.last_name}</div>
                        <div className="text-xs text-gray-500">{u.email}</div>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs">{u.username}</td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {roleNames.map(name => (
                            <Badge key={name} variant={name === "Admin" ? "info" : "neutral"}>{name}</Badge>
                          ))}
                          {roleNames.length > 1 && (
                            <Badge variant="warning">{roleNames.length} roles</Badge>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs text-gray-500">
                        {u.staff ? (
                          <div>
                            <div className="font-mono">{u.staff.employee_id}</div>
                            {u.staff.designation && <div>{u.staff.designation}</div>}
                          </div>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge active={u.is_active} mustChange={u.must_change_password} />
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex justify-end gap-1">
                          {can("update_user") && (
                            <Button
                              variant="ghost"
                              size="sm"
                              title="Edit profile & roles (add, change or take back)"
                              onClick={() => openEdit(u)}
                            >
                              <Pencil className="w-4 h-4 text-indigo-600" />
                            </Button>
                          )}
                          {can("update_user") && (
                            <Button
                              variant="ghost"
                              size="sm"
                              title={u.is_active ? "Deactivate (revokes access immediately)" : "Activate"}
                              onClick={() => {
                                if (
                                  u.is_active &&
                                  !confirm(
                                    `Deactivate "${u.username}"? Their sessions stop working on the very next request.`
                                  )
                                )
                                  return
                                toggleMutation.mutate({ id: u.id, is_active: !u.is_active })
                              }}
                            >
                              {u.is_active ? (
                                <ShieldOff className="w-4 h-4 text-red-500" />
                              ) : (
                                <ShieldCheck className="w-4 h-4 text-green-600" />
                              )}
                            </Button>
                          )}
                          {can("update_user") && (
                            <Button
                              variant="ghost"
                              size="sm"
                              title="Reset password (issues a temporary password)"
                              onClick={() => {
                                if (!confirm(`Reset the password for "${u.username}"?`)) return
                                resetMutation.mutate(u.id)
                              }}
                            >
                              <KeyRound className="w-4 h-4" />
                            </Button>
                          )}
                          {can("delete_user") && u.id !== me?.id && (
                            <Button
                              variant="ghost"
                              size="sm"
                              title="Delete account"
                              onClick={() => {
                                if (!confirm(`Delete the account "${u.username}" permanently?`)) return
                                deleteMutation.mutate(u.id)
                              }}
                            >
                              <Trash2 className="w-4 h-4 text-red-500" />
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* ---- Create account ---- */}
      <Modal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        title="Create Staff Account"
        size="lg"
      >
        <form onSubmit={submit} className="grid sm:grid-cols-2 gap-4">
          <Input
            label="Full Name (first)"
            value={form.first_name}
            onChange={e => setForm(p => ({ ...p, first_name: e.target.value }))}
            required
          />
          <Input
            label="Last Name"
            value={form.last_name}
            onChange={e => setForm(p => ({ ...p, last_name: e.target.value }))}
            required
          />
          <Input
            label="Employee ID"
            placeholder="e.g. TCH014 - leaves blank for non-staff logins"
            value={form.employee_id}
            onChange={e => setForm(p => ({ ...p, employee_id: e.target.value }))}
          />
          <Input
            label="Designation"
            placeholder="e.g. Exam Officer"
            value={form.designation}
            onChange={e => setForm(p => ({ ...p, designation: e.target.value }))}
            disabled={!form.employee_id.trim()}
          />
          <Input
            label="Email Address"
            type="email"
            value={form.email}
            onChange={e => setForm(p => ({ ...p, email: e.target.value }))}
            required
          />
          <Input
            label="Mobile Number"
            value={form.phone}
            onChange={e => setForm(p => ({ ...p, phone: e.target.value }))}
          />
          <Select
            label="Primary Role"
            placeholder="Select a role"
            value={form.role_id}
            onChange={e => setForm(p => ({ ...p, role_id: e.target.value }))}
            options={(roles || []).map(r => ({
              value: r.id,
              label: `${r.name}${r.is_system ? "" : " (custom)"}${r.is_overridden ? " *" : ""}`,
            }))}
            required
          />
          <Select
            label="Department"
            placeholder="No department"
            value={form.department_id}
            onChange={e => setForm(p => ({ ...p, department_id: e.target.value }))}
            options={(departments || []).map(d => ({ value: d.id, label: d.name }))}
          />
          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Additional Roles <span className="text-gray-400 font-normal">(multi-role staff)</span>
            </label>
            <RoleChips
              roles={(roles || []).filter(r => String(r.id) !== form.role_id)}
              selected={form.extra_role_ids}
              onToggle={id =>
                setForm(p => ({
                  ...p,
                  extra_role_ids: p.extra_role_ids.includes(id)
                    ? p.extra_role_ids.filter(x => x !== id)
                    : [...p.extra_role_ids, id],
                }))
              }
            />
            <p className="text-xs text-gray-400 mt-1">
              One login can hold several roles (e.g. Teacher + Exam Officer) - permissions are merged.
              Click a selected chip again to take that role back.
            </p>
          </div>
          <Input
            label="Username"
            placeholder="Login ID (unique across the system)"
            value={form.username}
            onChange={e => setForm(p => ({ ...p, username: e.target.value }))}
            required
          />
          <Select
            label="Account Status"
            value={form.is_active}
            onChange={e => setForm(p => ({ ...p, is_active: e.target.value }))}
            options={[
              { value: "true", label: "Active" },
              { value: "false", label: "Inactive" },
            ]}
          />
          <div className="sm:col-span-2 flex justify-end gap-3 pt-2 border-t">
            <Button variant="secondary" type="button" onClick={() => setShowCreate(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={createMutation.isPending}>
              <UserPlus className="w-4 h-4 mr-2" /> Create Staff Account
            </Button>
          </div>
        </form>
      </Modal>

      {/* ---- Edit account: profile + roles (add / change / take back) ---- */}
      <Modal
        open={!!editTarget}
        onClose={() => setEditTarget(null)}
        title={`Edit Account - ${editTarget?.username ?? ""}`}
        size="lg"
      >
        {editTarget && (
          <form onSubmit={submitEdit} className="grid sm:grid-cols-2 gap-4">
            <div className="sm:col-span-2 bg-blue-50 border border-blue-100 rounded-lg p-3 text-xs text-blue-800">
              Roles can be <b>added</b>, <b>changed</b> or <b>taken back</b> here. A removed role stops
              working on the person&apos;s very next request (no re-login needed), and the portal they
              land on follows the Primary Role below.
            </div>

            <Input
              label="First Name"
              value={editForm.first_name}
              onChange={e => setEditForm(p => ({ ...p, first_name: e.target.value }))}
              required
            />
            <Input
              label="Last Name"
              value={editForm.last_name}
              onChange={e => setEditForm(p => ({ ...p, last_name: e.target.value }))}
              required
            />
            <Input
              label="Email Address"
              type="email"
              value={editForm.email}
              onChange={e => setEditForm(p => ({ ...p, email: e.target.value }))}
              required
            />
            <Input
              label="Mobile Number"
              value={editForm.phone}
              onChange={e => setEditForm(p => ({ ...p, phone: e.target.value }))}
            />
            <Input label="Username (login ID)" value={editTarget.username} disabled />
            {editTarget.staff && (
              <Input label="Employee ID" value={editTarget.staff.employee_id} disabled />
            )}

            <Select
              label="Primary Role"
              placeholder="Select a role"
              value={editForm.role_id}
              onChange={e => setEditForm(p => ({ ...p, role_id: e.target.value }))}
              options={(roles || []).map(r => ({
                value: r.id,
                label: `${r.name}${r.is_system ? "" : " (custom)"}${r.is_overridden ? " *" : ""}`,
              }))}
              required
            />

            <div className="sm:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Additional Roles{" "}
                <span className="text-gray-400 font-normal">
                  (click a selected chip again to remove it)
                </span>
              </label>
              <RoleChips
                roles={(roles || []).filter(r => String(r.id) !== editForm.role_id)}
                selected={editForm.extra_role_ids}
                onToggle={id =>
                  setEditForm(p => ({
                    ...p,
                    extra_role_ids: p.extra_role_ids.includes(id)
                      ? p.extra_role_ids.filter(x => x !== id)
                      : [...p.extra_role_ids, id],
                  }))
                }
              />
              <p className="text-xs text-gray-400 mt-1">
                This account will hold {1 + editForm.extra_role_ids.length} role(s) - permissions are
                the union of all of them.
              </p>
            </div>

            {editTarget.id !== me?.id && (
              <label className="sm:col-span-2 flex items-start gap-2 text-sm text-gray-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={editForm.must_change_password}
                  onChange={e =>
                    setEditForm(p => ({ ...p, must_change_password: e.target.checked }))
                  }
                  className="mt-0.5 rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                />
                <span>
                  Require a password change on next login
                  <span className="block text-xs text-gray-400">
                    Locks the account to the change-password screen until a new password is picked.
                    Untick to release an existing lock.
                  </span>
                </span>
              </label>
            )}

            <div className="sm:col-span-2 flex justify-end gap-3 pt-2 border-t">
              <Button variant="secondary" type="button" onClick={() => setEditTarget(null)}>
                Cancel
              </Button>
              <Button type="submit" loading={editMutation.isPending}>
                <Check className="w-4 h-4 mr-2" /> Save Changes
              </Button>
            </div>
          </form>
        )}
      </Modal>

      {/* ---- One-time credentials ---- */}
      <Modal
        open={!!credentials}
        onClose={() => setCredentials(null)}
        title="Login Credentials - shown once"
      >
        {credentials && (
          <div className="space-y-4">
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3 text-sm text-yellow-800">
              Copy these now - the password is never shown again. The employee will be asked to
              change it on first login.
            </div>
            <div className="bg-gray-50 rounded-lg p-4 font-mono text-sm space-y-2">
              <div className="flex items-center justify-between gap-3">
                <span className="min-w-0 truncate">
                  <span className="text-gray-500 font-sans">Username:</span> {credentials.username}
                </span>
                <button
                  type="button"
                  title="Copy username only"
                  className="shrink-0 p-1.5 rounded hover:bg-white cursor-pointer"
                  onClick={() => {
                    navigator.clipboard.writeText(credentials.username)
                    toast.success("Username copied")
                  }}
                >
                  <Copy className="w-4 h-4 text-gray-500" />
                </button>
              </div>
              <div className="flex items-center justify-between gap-3">
                <span className="min-w-0 truncate">
                  <span className="text-gray-500 font-sans">Password:</span> {credentials.password}
                </span>
                <button
                  type="button"
                  title="Copy password only"
                  className="shrink-0 p-1.5 rounded hover:bg-white cursor-pointer"
                  onClick={() => {
                    navigator.clipboard.writeText(credentials.password)
                    toast.success("Password copied")
                  }}
                >
                  <Copy className="w-4 h-4 text-gray-500" />
                </button>
              </div>
            </div>
            <p className="text-xs text-gray-500">
              Tip: copy each value with its own button - selecting the whole block also grabs the
              words &quot;Username:&quot; and &quot;Password:&quot;, which makes sign-in fail.
            </p>
            <div className="flex justify-end gap-3">
              <Button
                variant="outline"
                onClick={() => {
                  navigator.clipboard.writeText(
                    `Username: ${credentials.username}\nPassword: ${credentials.password}`
                  )
                  setCopied(true)
                  toast.success("Copied to clipboard")
                }}
              >
                {copied ? <Check className="w-4 h-4 mr-2 text-green-600" /> : <Copy className="w-4 h-4 mr-2" />}
                {copied ? "Copied" : "Copy credentials"}
              </Button>
              <Button onClick={() => setCredentials(null)}>Done</Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

export default function StaffPage() {
  return (
    <PermissionGate codename="view_user">
      <StaffPageInner />
    </PermissionGate>
  )
}
