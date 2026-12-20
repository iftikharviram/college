"use client"

import { useQuery } from "@tanstack/react-query"
import { useState } from "react"
import { auditApi } from "@/lib/api"
import { Card, CardContent } from "@/components/ui/card"
import Input from "@/components/ui/input"
import Select from "@/components/ui/select"
import { Spinner } from "@/components/ui/spinner"
import type { LoginHistory } from "@/lib/types"
import { History, Search, CheckCircle2, XCircle, MonitorSmartphone } from "lucide-react"
import { PermissionGate } from "@/components/permission-gate"

function LoginHistoryPageInner() {
  const [success, setSuccess] = useState("")
  const [username, setUsername] = useState("")

  const { data: rows, isLoading } = useQuery({
    queryKey: ["login-history", success, username],
    // Keep the previous rows while the filter's request is in flight - a new
    // query key must not unmount the filter box (it drops focus per keystroke).
    placeholderData: previous => previous,
    queryFn: () =>
      auditApi
        .loginHistory({
          limit: 300,
          success: success === "" ? undefined : success === "true",
          username: username || undefined,
        })
        .then(r => r.data as LoginHistory[]),
  })

  // First load only - while a filter change refetches, keep the page mounted
  // so the filter box keeps focus.
  if (isLoading && !rows) return <Spinner />

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Login History</h1>
          <p className="text-sm text-gray-500">
            Every sign-in attempt for this college - successful and failed.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <Input
              placeholder="Filter by username..."
              value={username}
              onChange={e => setUsername(e.target.value)}
              className="w-48 pl-9"
            />
          </div>
          <Select
            value={success}
            onChange={e => setSuccess(e.target.value)}
            options={[
              { value: "", label: "All attempts" },
              { value: "true", label: "Successful only" },
              { value: "false", label: "Failed only" },
            ]}
            className="w-44"
          />
        </div>
      </div>

      {!rows?.length ? (
        <Card>
          <CardContent className="py-12 text-center text-gray-500">
            <History className="w-10 h-10 mx-auto text-gray-300 mb-3" />
            <p className="text-sm">No sign-in attempts recorded yet.</p>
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
                    <th className="px-4 py-3">Username</th>
                    <th className="px-4 py-3">Result</th>
                    <th className="px-4 py-3">IP address</th>
                    <th className="px-4 py-3">Device</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map(row => (
                    <tr key={row.id} className="border-b last:border-0 hover:bg-gray-50">
                      <td className="px-4 py-3 whitespace-nowrap text-xs text-gray-500">
                        {new Date(row.created_at).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs">
                        {row.username}
                        {row.user_full_name && (
                          <span className="font-sans text-gray-400 ml-2">{row.user_full_name}</span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        {row.success ? (
                          <span className="inline-flex items-center gap-1 text-xs text-green-700 bg-green-50 px-2 py-0.5 rounded-full">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Success
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-xs text-red-700 bg-red-50 px-2 py-0.5 rounded-full">
                            <XCircle className="w-3.5 h-3.5" /> Failed
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-gray-500">{row.ip || "—"}</td>
                      <td className="px-4 py-3 text-xs text-gray-500 max-w-56 truncate" title={row.user_agent || ""}>
                        {row.user_agent ? (
                          <span className="flex items-center gap-1">
                            <MonitorSmartphone className="w-3.5 h-3.5 shrink-0" />
                            {row.user_agent}
                          </span>
                        ) : (
                          "—"
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

export default function LoginHistoryPage() {
  return (
    <PermissionGate codename="view_loginhistory">
      <LoginHistoryPageInner />
    </PermissionGate>
  )
}
