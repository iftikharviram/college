"use client"

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { rolesApi, permissionsApi } from "@/lib/api"
import { Card, CardContent } from "@/components/ui/card"
import Button from "@/components/ui/button"
import Input from "@/components/ui/input"
import { Modal } from "@/components/ui/modal"
import { Spinner } from "@/components/ui/spinner"
import { Badge } from "@/components/ui/badge"
import { apiErrorMessage } from "@/lib/utils"
import { usePermission } from "@/lib/auth"
import type { Role, Permission } from "@/lib/types"
import { ShieldCheck, Plus, Pencil, Trash2, Users, SlidersHorizontal, Lock } from "lucide-react"
import { toast } from "sonner"
import { PermissionGate } from "@/components/permission-gate"

/** Group permissions under their module for a readable matrix. */
function moduleOf(p: Permission): string {
  const name = p.name || p.codename
  // "View Audit Log" -> "Audit Log"; strip the verb first.
  const verbs = ["View ", "Create ", "Update ", "Delete ", "Manage ", "Approve ", "Submit ", "Review ", "Publish ", "Reset ", "Reverse ", "Pay ", "Issue "]
  let base = name
  for (const v of verbs) {
    if (base.startsWith(v)) {
      base = base.slice(v.length)
      break
    }
  }
  return base.trim() || "Other"
}

function RolesPageInner() {
  const queryClient = useQueryClient()
  const { can } = usePermission()

  const [search, setSearch] = useState("")
  const [showCreate, setShowCreate] = useState(false)
  const [newRole, setNewRole] = useState({ name: "", description: "" })
  /** The role whose permission matrix is open. */
  const [matrixRole, setMatrixRole] = useState<Role | null>(null)
  const [checked, setChecked] = useState<Set<number>>(new Set())
  const [matrixSearch, setMatrixSearch] = useState("")

  const { data: roles, isLoading } = useQuery({
    queryKey: ["roles"],
    queryFn: () => rolesApi.list({ limit: 200 }).then(r => r.data as Role[]),
  })

  const { data: permissions } = useQuery({
    queryKey: ["permissions"],
    queryFn: () => permissionsApi.list({ limit: 500 }).then(r => r.data as Permission[]),
    enabled: !!matrixRole || showCreate,
  })

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["roles"] })

  const createMutation = useMutation({
    mutationFn: (payload: unknown) => rolesApi.create(payload),
    onSuccess: () => {
      invalidate()
      setShowCreate(false)
      setNewRole({ name: "", description: "" })
      toast.success("Custom role created")
    },
    onError: err => toast.error(apiErrorMessage(err, "Failed to create role")),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => rolesApi.remove(id),
    onSuccess: () => {
      invalidate()
      toast.success("Role deleted")
    },
    onError: err => toast.error(apiErrorMessage(err, "Failed to delete role")),
  })

  const saveMatrixMutation = useMutation({
    mutationFn: ({ id, ids }: { id: number; ids: number[] }) => rolesApi.setPermissions(id, ids),
    onSuccess: () => {
      invalidate()
      setMatrixRole(null)
      toast.success("Permissions saved")
    },
    onError: err => toast.error(apiErrorMessage(err, "Failed to save permissions")),
  })

  function openMatrix(role: Role) {
    setMatrixRole(role)
    setChecked(new Set((role.permissions || []).map(p => p.id)))
    setMatrixSearch("")
  }

  function submitCreate(e: React.FormEvent) {
    e.preventDefault()
    createMutation.mutate({
      name: newRole.name.trim(),
      description: newRole.description.trim() || null,
      permission_ids: [],
    })
  }

  const filteredRoles = (roles || []).filter(r => {
    const q = search.trim().toLowerCase()
    return !q || r.name.toLowerCase().includes(q)
  })

  // Matrix grouping: module name -> permissions.
  const visiblePerms = (permissions || []).filter(p => {
    const q = matrixSearch.trim().toLowerCase()
    return !q || p.name.toLowerCase().includes(q) || p.codename.toLowerCase().includes(q)
  })
  const groups = new Map<string, Permission[]>()
  for (const p of visiblePerms) {
    const mod = moduleOf(p)
    if (!groups.has(mod)) groups.set(mod, [])
    groups.get(mod)!.push(p)
  }

  if (isLoading) return <Spinner />

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Role Management</h1>
          <p className="text-sm text-gray-500">
            Built-in roles are shared by the platform - customise their permissions for your college
            only, or create your own roles.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Input
            placeholder="Search roles..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="w-48"
          />
          {can("create_role") && (
            <Button onClick={() => setShowCreate(true)}>
              <Plus className="w-4 h-4 mr-2" /> New Role
            </Button>
          )}
        </div>
      </div>

      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredRoles.map(role => (
          <Card key={role.id}>
            <CardContent className="py-5">
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-3">
                  <div className={`p-2 rounded-lg ${role.is_system ? "bg-blue-50" : "bg-indigo-50"}`}>
                    {role.is_system ? (
                      <ShieldCheck className="w-5 h-5 text-blue-600" />
                    ) : (
                      <SlidersHorizontal className="w-5 h-5 text-indigo-600" />
                    )}
                  </div>
                  <div>
                    <h3 className="font-semibold flex items-center gap-2">
                      {role.name}
                      {role.is_system ? (
                        <Badge variant="neutral">Built-in</Badge>
                      ) : (
                        <Badge variant="info">Custom</Badge>
                      )}
                      {role.is_overridden && <Badge variant="warning">Customised</Badge>}
                    </h3>
                    {role.description && (
                      <p className="text-xs text-gray-500 mt-0.5">{role.description}</p>
                    )}
                    <div className="flex gap-3 mt-2 text-xs text-gray-500">
                      <span className="flex items-center gap-1">
                        <SlidersHorizontal className="w-3.5 h-3.5" />
                        {role.permissions?.length ?? 0} permissions
                      </span>
                      <span className="flex items-center gap-1">
                        <Users className="w-3.5 h-3.5" />
                        {role.user_count ?? 0} users
                      </span>
                    </div>
                  </div>
                </div>
              </div>
              <div className="flex gap-2 mt-4">
                {can("update_role") && (
                  <Button variant="outline" size="sm" className="flex-1" onClick={() => openMatrix(role)}>
                    <Pencil className="w-3.5 h-3.5 mr-1.5" /> Permissions
                  </Button>
                )}
                {!role.is_system && can("delete_role") && (
                  <Button
                    variant="ghost"
                    size="sm"
                    title={
                      (role.user_count ?? 0) > 0
                        ? "Role is still assigned to users"
                        : "Delete custom role"
                    }
                    onClick={() => {
                      if (!confirm(`Delete the custom role "${role.name}"?`)) return
                      deleteMutation.mutate(role.id)
                    }}
                  >
                    <Trash2 className="w-4 h-4 text-red-500" />
                  </Button>
                )}
                {role.is_system && (
                  <span className="self-center text-xs text-gray-400 flex items-center gap-1">
                    <Lock className="w-3 h-3" /> read-only
                  </span>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* ---- Create custom role ---- */}
      <Modal open={showCreate} onClose={() => setShowCreate(false)} title="Create Custom Role">
        <form onSubmit={submitCreate} className="space-y-4">
          <Input
            label="Role Name"
            placeholder="e.g. HR Manager"
            value={newRole.name}
            onChange={e => setNewRole(p => ({ ...p, name: e.target.value }))}
            required
          />
          <Input
            label="Description"
            placeholder="What this role is responsible for"
            value={newRole.description}
            onChange={e => setNewRole(p => ({ ...p, description: e.target.value }))}
          />
          <p className="text-xs text-gray-500">
            Create the role first, then open <b>Permissions</b> to pick what it can access.
          </p>
          <div className="flex justify-end gap-3 pt-2 border-t">
            <Button variant="secondary" type="button" onClick={() => setShowCreate(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={createMutation.isPending}>Create Role</Button>
          </div>
        </form>
      </Modal>

      {/* ---- Permission matrix ---- */}
      <Modal
        open={!!matrixRole}
        onClose={() => setMatrixRole(null)}
        title={`Permissions - ${matrixRole?.name ?? ""}`}
        size="xl"
      >
        {matrixRole && (
          <div className="space-y-4">
            <div className="bg-blue-50 border border-blue-100 rounded-lg p-3 text-xs text-blue-800">
              {matrixRole.is_system
                ? "These permissions apply to YOUR college only - other colleges keep the platform defaults."
                : "This custom role's permissions apply wherever the role is assigned."}
              {" "}A user holding several roles gets the UNION of them all.
            </div>

            <div className="flex items-center justify-between gap-3">
              <Input
                placeholder="Filter permissions..."
                value={matrixSearch}
                onChange={e => setMatrixSearch(e.target.value)}
                className="w-64"
              />
              <div className="flex gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setChecked(new Set((permissions || []).map(p => p.id)))}
                >
                  Select all
                </Button>
                <Button variant="ghost" size="sm" onClick={() => setChecked(new Set())}>
                  Clear
                </Button>
              </div>
            </div>

            <div className="max-h-[50vh] overflow-y-auto border rounded-lg divide-y">
              {[...groups.entries()].map(([mod, perms]) => (
                <div key={mod} className="p-3">
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="text-xs font-semibold uppercase text-gray-500">{mod}</h4>
                    <button
                      type="button"
                      className="text-xs text-indigo-600 hover:underline cursor-pointer"
                      onClick={() =>
                        setChecked(prev => {
                          const next = new Set(prev)
                          const allOn = perms.every(p => next.has(p.id))
                          for (const p of perms) {
                            if (allOn) next.delete(p.id)
                            else next.add(p.id)
                          }
                          return next
                        })
                      }
                    >
                      {perms.every(p => checked.has(p.id)) ? "Unselect all" : "Select all"}
                    </button>
                  </div>
                  <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-1.5">
                    {perms.map(p => (
                      <label
                        key={p.id}
                        className="flex items-center gap-2 text-sm px-2 py-1.5 rounded hover:bg-gray-50 cursor-pointer"
                      >
                        <input
                          type="checkbox"
                          checked={checked.has(p.id)}
                          onChange={() =>
                            setChecked(prev => {
                              const next = new Set(prev)
                              if (next.has(p.id)) next.delete(p.id)
                              else next.add(p.id)
                              return next
                            })
                          }
                          className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500 cursor-pointer"
                        />
                        <span className="truncate" title={p.codename}>{p.name}</span>
                      </label>
                    ))}
                  </div>
                </div>
              ))}
              {visiblePerms.length === 0 && (
                <div className="p-6 text-center text-sm text-gray-500">No permissions match.</div>
              )}
            </div>

            <div className="flex items-center justify-between gap-3 pt-2 border-t">
              <span className="text-sm text-gray-500">
                {checked.size} of {permissions?.length ?? 0} selected
              </span>
              <div className="flex gap-3">
                <Button variant="secondary" onClick={() => setMatrixRole(null)}>
                  Cancel
                </Button>
                <Button
                  loading={saveMatrixMutation.isPending}
                  onClick={() =>
                    saveMatrixMutation.mutate({ id: matrixRole.id, ids: [...checked] })
                  }
                >
                  Save Permissions
                </Button>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

export default function RolesPage() {
  return (
    <PermissionGate codename="view_role">
      <RolesPageInner />
    </PermissionGate>
  )
}
