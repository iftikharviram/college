"use client"

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import Image from "next/image"
import { useRef, useState } from "react"
import { collegesApi, platformApi } from "@/lib/api"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
import Button from "@/components/ui/button"
import Input from "@/components/ui/input"
import { Modal } from "@/components/ui/modal"
import { Spinner } from "@/components/ui/spinner"
import { apiErrorMessage, formatDate } from "@/lib/utils"
import type { College, CollegeAdmin } from "@/lib/types"
import { Plus, Pencil, Trash2, Building2, Phone, Mail, MapPin, Upload, ImageIcon, KeyRound, Lock, UserX, UserCheck, UserPlus } from "lucide-react"
import { toast } from "sonner"
import { PermissionGate } from "@/components/permission-gate"

type AdminActionType = "create" | "username" | "password" | "toggle"

/** One college card's "College Admin" line: the login ID + status and the
 *  superadmin controls (reset ID / reset password / deactivate / activate). */
function CollegeAdminRow({
  college,
  admin,
  onAction,
}: {
  college: College
  admin?: CollegeAdmin
  onAction: (type: AdminActionType, college: College) => void
}) {
  return (
    <div className="flex items-center justify-between gap-2">
      <div className="min-w-0">
        <p className="text-xs text-gray-400">College Admin</p>
        {admin ? (
          <p className="text-sm font-medium font-mono truncate">
            {admin.username}
            <span
              className={`ml-2 inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-sans ${
                admin.is_active ? "bg-green-50 text-green-600" : "bg-red-50 text-red-500"
              }`}
            >
              <span className={`w-1.5 h-1.5 rounded-full ${admin.is_active ? "bg-green-500" : "bg-red-400"}`} />
              {admin.is_active ? "Active" : "Deactivated"}
            </span>
          </p>
        ) : (
          <p className="text-sm text-gray-500">No admin ID yet</p>
        )}
      </div>
      <div className="flex gap-1 shrink-0">
        {admin ? (
          <>
            <Button variant="ghost" size="sm" title="Reset admin ID" onClick={() => onAction("username", college)}>
              <KeyRound className="w-4 h-4" />
            </Button>
            <Button variant="ghost" size="sm" title="Reset admin password" onClick={() => onAction("password", college)}>
              <Lock className="w-4 h-4" />
            </Button>
            <Button
              variant="ghost"
              size="sm"
              title={admin.is_active ? "Deactivate admin" : "Activate admin"}
              onClick={() => onAction("toggle", college)}
            >
              {admin.is_active ? <UserX className="w-4 h-4 text-red-500" /> : <UserCheck className="w-4 h-4 text-green-600" />}
            </Button>
          </>
        ) : (
          <Button variant="ghost" size="sm" title="Create college admin ID" onClick={() => onAction("create", college)}>
            <UserPlus className="w-4 h-4" />
          </Button>
        )}
      </div>
    </div>
  )
}

function CollegesPageInner() {
  const queryClient = useQueryClient()
  const [showModal, setShowModal] = useState(false)
  const [editId, setEditId] = useState<number | null>(null)
  const [form, setForm] = useState({
    name: "",
    code: "",
    campus_code: "",
    address: "",
    phone: "",
    email: "",
    logo_url: "",
    is_active: true,
    admin_username: "",
    admin_password: "",
  })
  const [logoFile, setLogoFile] = useState<File | null>(null)
  const [logoPreview, setLogoPreview] = useState<string | null>(null)
  const logoInputRef = useRef<HTMLInputElement>(null)

  // Which college-admin action the modal is performing right now.
  const [adminAction, setAdminAction] = useState<{ type: AdminActionType; college: College } | null>(null)
  const [adminUsername, setAdminUsername] = useState("")
  const [adminPassword, setAdminPassword] = useState("")

  const { data: colleges, isLoading } = useQuery({
    queryKey: ["colleges"],
    queryFn: () => collegesApi.list({ limit: 200 }).then(r => r.data as College[]),
  })

  const { data: collegeAdmins } = useQuery({
    queryKey: ["college-admins"],
    queryFn: () => collegesApi.admins().then(r => r.data as CollegeAdmin[]),
  })

  const adminFor = (collegeId: number) => collegeAdmins?.find(a => a.college_id === collegeId)

  const createCollege = useMutation({
    mutationFn: async ({ data, logo }: { data: unknown; logo?: File | null }) => {
      const res = await collegesApi.create(data)
      if (logo) await collegesApi.uploadLogo((res.data as College).id, logo)
      return res
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["colleges"] })
      setShowModal(false)
      resetForm()
      toast.success("College created")
    },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed")),
  })

  const updateCollege = useMutation({
    mutationFn: async ({ id, data, logo }: { id: number; data: unknown; logo?: File | null }) => {
      const res = await collegesApi.update(id, data)
      if (logo) await collegesApi.uploadLogo(id, logo)
      return res
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["colleges"] })
      setShowModal(false)
      resetForm()
      toast.success("College updated")
    },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed")),
  })

  const deleteCollege = useMutation({
    mutationFn: (id: number) => collegesApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["colleges"] })
      toast.success("College deleted")
    },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed")),
  })

  // The tenant kill switch: suspension flips colleges.is_active, which stops
  // that college's logins and kills its already-issued tokens on the next
  // request. Reactivate and everything works again.
  const toggleSuspend = useMutation({
    mutationFn: ({ id, suspend }: { id: number; suspend: boolean }) =>
      suspend ? platformApi.suspendCollege(id) : platformApi.activateCollege(id),
    onSuccess: (_res, { suspend }) => {
      queryClient.invalidateQueries({ queryKey: ["colleges"] })
      queryClient.invalidateQueries({ queryKey: ["platform-dashboard"] })
      toast.success(suspend ? "College suspended - its logins are blocked" : "College activated")
    },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed")),
  })

  const createCollegeAdmin = useMutation({
    mutationFn: ({ collegeId, data }: { collegeId: number; data: unknown }) => collegesApi.createAdmin(collegeId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["college-admins"] })
      closeAdminAction()
      toast.success("College admin created")
    },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed")),
  })

  const updateCollegeAdmin = useMutation({
    mutationFn: ({ collegeId, data, message }: { collegeId: number; data: unknown; message: string }) =>
      collegesApi.updateAdmin(collegeId, data).then(() => message),
    onSuccess: (message) => {
      queryClient.invalidateQueries({ queryKey: ["college-admins"] })
      closeAdminAction()
      toast.success(message)
    },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed")),
  })

  const adminBusy = createCollegeAdmin.isPending || updateCollegeAdmin.isPending

  function closeAdminAction() {
    setAdminAction(null)
    setAdminUsername("")
    setAdminPassword("")
  }

  function openAdminAction(type: AdminActionType, college: College) {
    setAdminUsername("")
    setAdminPassword("")
    setAdminAction({ type, college })
  }

  function handleAdminSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!adminAction) return
    const { type, college } = adminAction
    if (type === "create") {
      if (adminPassword.length < 6) {
        toast.error("Password must be at least 6 characters")
        return
      }
      createCollegeAdmin.mutate({
        collegeId: college.id,
        data: { username: adminUsername.trim(), password: adminPassword },
      })
    } else if (type === "username") {
      updateCollegeAdmin.mutate({
        collegeId: college.id,
        data: { username: adminUsername.trim() },
        message: "College admin ID reset",
      })
    } else if (type === "password") {
      if (adminPassword.length < 6) {
        toast.error("Password must be at least 6 characters")
        return
      }
      updateCollegeAdmin.mutate({
        collegeId: college.id,
        data: { password: adminPassword },
        message: "College admin password reset",
      })
    } else {
      const admin = adminFor(college.id)
      updateCollegeAdmin.mutate({
        collegeId: college.id,
        data: { is_active: !admin?.is_active },
        message: admin?.is_active ? "College admin deactivated" : "College admin activated",
      })
    }
  }

  function resetForm() {
    setForm({ name: "", code: "", campus_code: "", address: "", phone: "", email: "", logo_url: "", is_active: true, admin_username: "", admin_password: "" })
    setEditId(null)
    setLogoFile(null)
    setLogoPreview(null)
    if (logoInputRef.current) logoInputRef.current.value = ""
  }

  function openCreate() {
    resetForm()
    setShowModal(true)
  }

  function openEdit(college: College) {
    setEditId(college.id)
    setForm({
      name: college.name,
      code: college.code,
      campus_code: college.campus_code || "",
      address: college.address || "",
      phone: college.phone || "",
      email: college.email || "",
      logo_url: college.logo_url || "",
      is_active: college.is_active,
      admin_username: "",
      admin_password: "",
    })
    setLogoFile(null)
    setLogoPreview(null)
    if (logoInputRef.current) logoInputRef.current.value = ""
    setShowModal(true)
  }

  function handleLogoSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file) return
    if (!file.type.startsWith("image/")) {
      toast.error("Please choose an image file (JPG, PNG, GIF or WebP)")
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      toast.error("Logo must be smaller than 5MB")
      return
    }
    setLogoFile(file)
    setLogoPreview(URL.createObjectURL(file))
  }

  function clearLogoSelection() {
    setLogoFile(null)
    setLogoPreview(null)
    if (logoInputRef.current) logoInputRef.current.value = ""
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const payload: Record<string, unknown> = {
      name: form.name,
      code: form.code,
      campus_code: form.campus_code || null,
      address: form.address || null,
      phone: form.phone || null,
      email: form.email || null,
      logo_url: form.logo_url || null,
      is_active: form.is_active,
    }
    if (editId) {
      updateCollege.mutate({ id: editId, data: payload, logo: logoFile })
    } else {
      // A new college comes with its own college-admin login.
      const adminUsername = form.admin_username.trim()
      if (!adminUsername) {
        toast.error("Enter a college admin ID")
        return
      }
      if (form.admin_password.length < 6) {
        toast.error("College admin password must be at least 6 characters")
        return
      }
      payload.admin_username = adminUsername
      payload.admin_password = form.admin_password
      createCollege.mutate({ data: payload, logo: logoFile })
    }
  }

  if (isLoading) return <Spinner />

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div>
          <h1 className="text-2xl font-bold">Colleges</h1>
          <p className="text-sm text-gray-500 mt-1">Manage all colleges in the system</p>
        </div>
        <Button onClick={openCreate}><Plus className="w-4 h-4 mr-2" /> Add College</Button>
      </div>

      {!colleges || colleges.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <Building2 className="w-12 h-12 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-500">No colleges found</p>
            <Button className="mt-4" onClick={openCreate}>Create your first college</Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {colleges.map(college => (
            <Card key={college.id} className={!college.is_active ? "opacity-60" : ""}>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center shrink-0">
                      {college.logo_url ? (
                        <Image src={collegesApi.logoUrl(college.logo_url) || college.logo_url} alt={college.name} width={40} height={40} unoptimized className="w-10 h-10 rounded-lg object-cover" />
                      ) : (
                        <Building2 className="w-5 h-5 text-blue-600" />
                      )}
                    </div>
                    <div>
                      <h3 className="font-semibold">{college.name}</h3>
                      <p className="text-xs text-gray-500 font-mono">
                        {college.code}
                        {college.campus_code && <span className="ml-2 text-blue-600">PSID campus {college.campus_code}</span>}
                      </p>
                    </div>
                  </div>
                  <div className="flex gap-1 shrink-0">
                    <Button variant="ghost" size="sm" onClick={() => openEdit(college)}><Pencil className="w-4 h-4" /></Button>
                    <Button variant="ghost" size="sm" onClick={() => { if (confirm(`Delete college "${college.name}"?`)) deleteCollege.mutate(college.id) }}><Trash2 className="w-4 h-4 text-red-500" /></Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-2 text-sm text-gray-600">
                  {college.address && (
                    <div className="flex items-center gap-2">
                      <MapPin className="w-4 h-4 text-gray-400 shrink-0" />
                      <span className="truncate">{college.address}</span>
                    </div>
                  )}
                  {college.phone && (
                    <div className="flex items-center gap-2">
                      <Phone className="w-4 h-4 text-gray-400 shrink-0" />
                      <span>{college.phone}</span>
                    </div>
                  )}
                  {college.email && (
                    <div className="flex items-center gap-2">
                      <Mail className="w-4 h-4 text-gray-400 shrink-0" />
                      <span className="truncate">{college.email}</span>
                    </div>
                  )}
                </div>
                <div className="mt-3 pt-3 border-t border-gray-100">
                  <CollegeAdminRow college={college} admin={adminFor(college.id)} onAction={openAdminAction} />
                </div>
                <div className="mt-3 pt-3 border-t border-gray-100 flex items-center justify-between gap-2 text-xs text-gray-400">
                  <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full ${college.is_active ? "bg-green-50 text-green-600" : "bg-gray-100 text-gray-500"}`}>
                    <span className={`w-1.5 h-1.5 rounded-full ${college.is_active ? "bg-green-500" : "bg-gray-400"}`} />
                    {college.is_active ? "Active" : "Suspended"}
                  </span>
                  <div className="flex items-center gap-2">
                    <span>Created {formatDate(college.created_at)}</span>
                    <Button
                      variant={college.is_active ? "danger" : "outline"}
                      size="sm"
                      disabled={toggleSuspend.isPending}
                      title={
                        college.is_active
                          ? "Suspend: block this college's logins immediately"
                          : "Activate: let this college's users sign in again"
                      }
                      onClick={() => {
                        if (
                          college.is_active
                            ? confirm(
                                `Suspend "${college.name}"? Every user of that college is logged out and cannot sign in until you activate it again.`
                              )
                            : confirm(`Activate "${college.name}"? Its users can sign in again.`)
                        ) {
                          toggleSuspend.mutate({ id: college.id, suspend: college.is_active })
                        }
                      }}
                    >
                      {college.is_active ? "Suspend" : "Activate"}
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <Modal open={showModal} onClose={() => { setShowModal(false); resetForm() }} title={editId ? "Edit College" : "Add College"}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="College Name"
            value={form.name}
            onChange={e => setForm(p => ({ ...p, name: e.target.value }))}
            placeholder="e.g. Green Valley College"
            required
          />
          <Input
            label="College Code"
            value={form.code}
            onChange={e => setForm(p => ({ ...p, code: e.target.value }))}
            placeholder="e.g. GVHS"
            required
            disabled={!!editId}
          />
          <Input
            label="Campus Code (PSID)"
            value={form.campus_code}
            onChange={e => setForm(p => ({ ...p, campus_code: e.target.value.replace(/\\D/g, "").slice(0, 3) }))}
            placeholder="e.g. 101"
            inputMode="numeric"
            maxLength={3}
          />
          <Input
            label="Address"
            value={form.address}
            onChange={e => setForm(p => ({ ...p, address: e.target.value }))}
            placeholder="Full address"
          />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Input
              label="Phone"
              value={form.phone}
              onChange={e => setForm(p => ({ ...p, phone: e.target.value }))}
              placeholder="Phone number"
            />
            <Input
              label="Email"
              type="email"
              value={form.email}
              onChange={e => setForm(p => ({ ...p, email: e.target.value }))}
              placeholder="Email address"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1.5">College Logo</label>
            <div className="flex items-center gap-3">
              <div className="w-16 h-16 rounded-lg border border-gray-200 bg-gray-50 flex items-center justify-center overflow-hidden shrink-0">
                {logoPreview ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={logoPreview} alt="Logo preview" className="w-full h-full object-cover" />
                ) : form.logo_url ? (
                  <Image
                    src={collegesApi.logoUrl(form.logo_url) || form.logo_url}
                    alt="Current logo"
                    width={64}
                    height={64}
                    unoptimized
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <ImageIcon className="w-5 h-5 text-gray-400" />
                )}
              </div>
              <div className="flex-1 min-w-0 space-y-1.5">
                <input
                  ref={logoInputRef}
                  type="file"
                  accept="image/jpeg,image/png,image/gif,image/webp"
                  onChange={handleLogoSelect}
                  className="hidden"
                />
                <div className="flex items-center gap-2 flex-wrap">
                  <Button type="button" variant="secondary" size="sm" onClick={() => logoInputRef.current?.click()}>
                    <Upload className="w-4 h-4 mr-1.5" /> Choose from device
                  </Button>
                  {logoFile && (
                    <Button type="button" variant="ghost" size="sm" onClick={clearLogoSelection}>
                      Remove
                    </Button>
                  )}
                </div>
                <p className="text-xs text-gray-500 truncate">
                  {logoFile ? logoFile.name : "JPG, PNG, GIF or WebP, max 5MB"}
                </p>
              </div>
            </div>
            <div className="mt-3">
              <Input
                label="Logo URL (optional, used if no file chosen)"
                value={form.logo_url}
                onChange={e => setForm(p => ({ ...p, logo_url: e.target.value }))}
                placeholder="https://..."
              />
            </div>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="is_active"
              checked={form.is_active}
              onChange={e => setForm(p => ({ ...p, is_active: e.target.checked }))}
              className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
            />
            <label htmlFor="is_active" className="text-sm font-medium text-gray-700">Active</label>
          </div>
          {!editId && (
            <div className="border-t border-gray-100 pt-4 space-y-3">
              <div>
                <h3 className="text-sm font-semibold text-gray-800">College Admin Login</h3>
                <p className="text-xs text-gray-500 mt-0.5">
                  The ID and password the college admin signs in with. You can reset or deactivate them later from this page.
                </p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Input
                  label="Admin ID"
                  value={form.admin_username}
                  onChange={e => setForm(p => ({ ...p, admin_username: e.target.value }))}
                  placeholder="e.g. gvhs.admin"
                  autoComplete="off"
                  required
                />
                <Input
                  label="Admin Password"
                  type="password"
                  value={form.admin_password}
                  onChange={e => setForm(p => ({ ...p, admin_password: e.target.value }))}
                  placeholder="Min 6 characters"
                  autoComplete="new-password"
                  minLength={6}
                  required
                />
              </div>
            </div>
          )}
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="secondary" type="button" onClick={() => { setShowModal(false); resetForm() }}>Cancel</Button>
            <Button type="submit" loading={createCollege.isPending || updateCollege.isPending}>{editId ? "Update" : "Create"}</Button>
          </div>
        </form>
      </Modal>

      <Modal
        open={!!adminAction}
        onClose={closeAdminAction}
        title={
          adminAction?.type === "create"
            ? "Create College Admin"
            : adminAction?.type === "username"
              ? "Reset College Admin ID"
              : adminAction?.type === "password"
                ? "Reset College Admin Password"
                : adminAction?.college.is_active
                  ? "Deactivate College Admin"
                  : "Activate College Admin"
        }
      >
        {adminAction && (
          <form onSubmit={handleAdminSubmit} className="space-y-4">
            <p className="text-sm text-gray-600">
              {adminAction.type === "toggle"
                ? adminAction.college.is_active
                  ? `Deactivating "${adminFor(adminAction.college.id)?.username}" blocks that login immediately - the college admin won't be able to sign in until you activate it again.`
                  : `"${adminFor(adminAction.college.id)?.username}" will be able to sign in again.`
                : `College: ${adminAction.college.name}`}
            </p>
            {(adminAction.type === "create" || adminAction.type === "username") && (
              <Input
                label="College Admin ID"
                value={adminUsername}
                onChange={e => setAdminUsername(e.target.value)}
                placeholder="e.g. gvhs.admin"
                autoComplete="off"
                required
              />
            )}
            {(adminAction.type === "create" || adminAction.type === "password") && (
              <Input
                label={adminAction.type === "create" ? "Password" : "New Password"}
                type="password"
                value={adminPassword}
                onChange={e => setAdminPassword(e.target.value)}
                placeholder="Min 6 characters"
                autoComplete="new-password"
                minLength={6}
                required
              />
            )}
            <div className="flex justify-end gap-3 pt-2">
              <Button variant="secondary" type="button" onClick={closeAdminAction}>Cancel</Button>
              <Button
                type="submit"
                variant={adminAction.type === "toggle" && adminAction.college.is_active ? "danger" : "primary"}
                loading={adminBusy}
              >
                {adminAction.type === "create"
                  ? "Create"
                  : adminAction.type === "username"
                    ? "Reset ID"
                    : adminAction.type === "password"
                      ? "Reset Password"
                      : adminAction.college.is_active
                        ? "Deactivate"
                        : "Activate"}
              </Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  )
}

export default function CollegesPage() {
  return (
    <PermissionGate superOnly>
      <CollegesPageInner />
    </PermissionGate>
  )
}
