"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { authApi, collegeSettingsApi } from "@/lib/api"
import { useAuth, usePermission } from "@/lib/auth"
import { apiErrorMessage, cn } from "@/lib/utils"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
import Button from "@/components/ui/button"
import Input from "@/components/ui/input"
import type { StudentPortalSettings } from "@/lib/types"
import { Eye, EyeOff, User, KeyRound } from "lucide-react"
import { toast } from "sonner"

export default function SettingsPage() {
  const { user } = useAuth()
  const { can } = usePermission()
  const queryClient = useQueryClient()
  const [passwordForm, setPasswordForm] = useState({ old_password: "", new_password: "", confirm_password: "" })

  // Only the college's own admins control what students may see.
  const managesCollege = can("update_college") && !!user?.college_id
  const portalQ = useQuery({
    queryKey: ["college-settings", "student-portal"],
    queryFn: () => collegeSettingsApi.studentPortal().then((r) => r.data as StudentPortalSettings),
    enabled: managesCollege,
  })
  // On by default - only a deliberate college opt-out hides the tab.
  const showFees = portalQ.data ? portalQ.data.show_fees_to_students : true

  const toggleFeesMutation = useMutation({
    mutationFn: (show: boolean) => collegeSettingsApi.updateStudentPortal({ show_fees_to_students: show }),
    onSuccess: (res) => {
      queryClient.setQueryData(["college-settings", "student-portal"], res.data)
      toast.success(
        res.data.show_fees_to_students
          ? "Students can now see their fee information"
          : "Fee information is now hidden from students"
      )
    },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed to update student portal settings")),
  })

  const changePasswordMutation = useMutation({
    mutationFn: (data: { old_password: string; new_password: string }) => authApi.changePassword(data),
    onSuccess: () => { setPasswordForm({ old_password: "", new_password: "", confirm_password: "" }); toast.success("Password changed") },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed to change password")),
  })

  const handleChangePassword = (e: React.FormEvent) => {
    e.preventDefault()
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      toast.error("Passwords do not match")
      return
    }
    changePasswordMutation.mutate({ old_password: passwordForm.old_password, new_password: passwordForm.new_password })
  }

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold">Settings</h1>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <User className="w-5 h-5 text-blue-600" />
            <h2 className="font-semibold">Profile</h2>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex justify-between text-sm"><span className="text-gray-500">Username</span><span className="font-medium">{user?.username}</span></div>
          <div className="flex justify-between text-sm"><span className="text-gray-500">Email</span><span>{user?.email || "-"}</span></div>
          <div className="flex justify-between text-sm"><span className="text-gray-500">Role</span><span>{user?.role?.name || "Super Admin"}</span></div>
          <div className="flex justify-between text-sm"><span className="text-gray-500">Status</span><span>{user?.is_active ? "Active" : "Inactive"}</span></div>
        </CardContent>
      </Card>

      {managesCollege && (
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              {portalQ.data?.show_fees_to_students ? (
                <Eye className="w-5 h-5 text-blue-600" />
              ) : (
                <EyeOff className="w-5 h-5 text-gray-400" />
              )}
              <h2 className="font-semibold">Student Portal</h2>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-sm font-medium text-gray-900">Show fees to students</p>
                <p className="text-xs text-gray-500 mt-1">
                  On by default: every student sees their own fee ledger and fee slips. Turn it off and students keep
                  only their profile, attendance, results and timetable.
                </p>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={showFees}
                aria-label="Show fees to students"
                disabled={portalQ.isLoading || toggleFeesMutation.isPending}
                onClick={() => toggleFeesMutation.mutate(!showFees)}
                className={cn(
                  "relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors cursor-pointer disabled:opacity-50",
                  showFees ? "bg-blue-600" : "bg-gray-300"
                )}
              >
                <span
                  className={cn(
                    "inline-block h-5 w-5 transform rounded-full bg-white transition-transform",
                    showFees ? "translate-x-5" : "translate-x-0.5"
                  )}
                />
              </button>
            </div>
            {portalQ.isError && (
              <p className="text-xs text-red-600">Could not load the student portal setting.</p>
            )}          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <KeyRound className="w-5 h-5 text-blue-600" />
            <h2 className="font-semibold">Change Password</h2>
          </div>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleChangePassword} className="space-y-4">
            <Input label="Current Password" type="password" value={passwordForm.old_password} onChange={e => setPasswordForm(p => ({ ...p, old_password: e.target.value }))} required />
            <Input label="New Password" type="password" value={passwordForm.new_password} onChange={e => setPasswordForm(p => ({ ...p, new_password: e.target.value }))} required />
            <Input label="Confirm Password" type="password" value={passwordForm.confirm_password} onChange={e => setPasswordForm(p => ({ ...p, confirm_password: e.target.value }))} required />
            <Button type="submit" loading={changePasswordMutation.isPending}>Change Password</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
