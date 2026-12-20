"use client"

import { useQuery } from "@tanstack/react-query"
import { useState } from "react"
import { auditApi } from "@/lib/api"
import { Card, CardContent } from "@/components/ui/card"
import Input from "@/components/ui/input"
import Select from "@/components/ui/select"
import { Spinner } from "@/components/ui/spinner"
import type { AuditLog } from "@/lib/types"
import { ScrollText, Search, UserPlus, KeyRound, ShieldOff, SlidersHorizontal, Trash2 } from "lucide-react"
import { PermissionGate } from "@/components/permission-gate"

/** Action -> label + icon so the trail reads at a glance. */
const ACTION_META: Record<string, { label: string; tone: string; icon: typeof UserPlus }> = {
  "user.create": { label: "Account created", tone: "bg-green-50 text-green-700", icon: UserPlus },
  "user.update": { label: "Account updated", tone: "bg-blue-50 text-blue-700", icon: UserPlus },
  "user.deactivate": { label: "Account deactivated", tone: "bg-red-50 text-red-700", icon: ShieldOff },
  "user.password_reset": { label: "Password reset", tone: "bg-yellow-50 text-yellow-700", icon: KeyRound },
  "user.delete": { label: "Account deleted", tone: "bg-red-50 text-red-700", icon: Trash2 },
  "role.create": { label: "Role created", tone: "bg-indigo-50 text-indigo-700", icon: SlidersHorizontal },
  "role.update": { label: "Role updated", tone: "bg-indigo-50 text-indigo-700", icon: SlidersHorizontal },
  "role.permissions": { label: "Permissions changed", tone: "bg-purple-50 text-purple-700", icon: SlidersHorizontal },
  "role.delete": { label: "Role deleted", tone: "bg-red-50 text-red-700", icon: Trash2 },
}

const FILTERS = [
  { value: "", label: "All actions" },
  { value: "user.create", label: "Account created" },
  { value: "user.deactivate", label: "Deactivations" },
  { value: "user.password_reset", label: "Password resets" },
  { value: "role.permissions", label: "Permission changes" },
  { value: "role.create", label: "Roles created" },
]

function AuditPageInner() {
  const [action, setAction] = useState("")
  const [search, setSearch] = useState("")

  const { data: logs, isLoading } = useQuery({
    queryKey: ["audit-logs", action],
    queryFn: () => auditApi.auditLogs({ limit: 300, action: action || undefined }).then(r => r.data as AuditLog[]),
  })

  const filtered = (logs || []).filter(log => {
    const q = search.trim().toLowerCase()
    if (!q) return true
    return (
      (log.detail || "").toLowerCase().includes(q) ||
      (log.actor_name || "").toLowerCase().includes(q) ||
      log.action.toLowerCase().includes(q)
    )
  })

  if (isLoading) return <Spinner />

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Audit Logs</h1>
          <p className="text-sm text-gray-500">
            Every account, role and permission change - who did what, and when.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <Input
              placeholder="Search detail or actor..."
              value={search}
              onChange={e => setSearch(e.target.value)}
              className="w-56 pl-9"
            />
          </div>
          <Select
            value={action}
            onChange={e => setAction(e.target.value)}
            options={FILTERS.map(f => ({ value: f.value, label: f.label }))}
            className="w-48"
          />
        </div>
      </div>

      {filtered.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center text-gray-500">
            <ScrollText className="w-10 h-10 mx-auto text-gray-300 mb-3" />
            <p className="text-sm">No audit entries yet - administrative actions will appear here.</p>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b bg-gray-50 text-left text-xs uppercase text-gray-500">
                    <th className="px-4 py-3">When</th>
                    <th className="px-4 py-3">Action</th>
                    <th className="px-4 py-3">By</th>
                    <th className="px-4 py-3">Detail</th>
                  </tr>
                </thead>
                <tbody>
                  {filtered.map(log => {
                    const meta = ACTION_META[log.action] ?? {
                      label: log.action,
                      tone: "bg-gray-100 text-gray-600",
                      icon: ScrollText,
                    }
                    const Icon = meta.icon
                    return (
                      <tr key={log.id} className="border-b last:border-0 hover:bg-gray-50">
                        <td className="px-4 py-3 whitespace-nowrap text-xs text-gray-500">
                          {new Date(log.created_at).toLocaleString()}
                        </td>
                        <td className="px-4 py-3">
                          <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs ${meta.tone}`}>
                            <Icon className="w-3.5 h-3.5" /> {meta.label}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-xs">{log.actor_name || "—"}</td>
                        <td className="px-4 py-3 text-xs text-gray-600">{log.detail || "—"}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

export default function AuditPage() {
  return (
    <PermissionGate codename="view_auditlog">
      <AuditPageInner />
    </PermissionGate>
  )
}
