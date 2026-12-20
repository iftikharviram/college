"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { useAuth, usePermission } from "@/lib/auth"
import { authApi } from "@/lib/api"
import { Card, CardContent } from "@/components/ui/card"
import Button from "@/components/ui/button"
import Input from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { apiErrorMessage } from "@/lib/utils"
import { KeyRound, ShieldCheck } from "lucide-react"
import { toast } from "sonner"

/**
 * First-login password change. A temporary password issued by the College
 * Admin only ever opens THIS screen: every other page (and every data API)
 * returns 403 until the account picks its own password.
 */
export default function ChangePasswordPage() {
  const router = useRouter()
  const { user, loading, fetchUser } = useAuth()
  const { roleName } = usePermission()
  const [oldPassword, setOldPassword] = useState("")
  const [newPassword, setNewPassword] = useState("")
  const [confirm, setConfirm] = useState("")
  const [saving, setSaving] = useState(false)

  const forced = !!user?.must_change_password

  useEffect(() => {
    if (!loading && !user) router.replace("/login")
  }, [loading, user, router])

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    if (newPassword !== confirm) {
      toast.error("New passwords do not match")
      return
    }
    if (newPassword.length < 6) {
      toast.error("Password must be at least 6 characters")
      return
    }
    setSaving(true)
    try {
      await authApi.changePassword({ old_password: oldPassword, new_password: newPassword })
      // Clear the lock server-side, then land on the right portal.
      await fetchUser()
      toast.success("Password changed successfully")
      const isStudent = !user?.is_superuser && (user?.role?.name ?? roleName) === "Student"
      router.push(isStudent ? "/profile" : "/dashboard")
    } catch (err) {
      toast.error(apiErrorMessage(err, "Could not change password"))
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <Spinner />

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-indigo-50 p-4">
      <Card className="w-full max-w-md">
        <CardContent className="py-8 px-8">
          <div className="text-center mb-6">
            <div className="inline-flex p-3 bg-blue-100 rounded-2xl mb-3">
              {forced ? <KeyRound className="w-8 h-8 text-blue-600" /> : <ShieldCheck className="w-8 h-8 text-blue-600" />}
            </div>
            <h1 className="text-xl font-bold">
              {forced ? "Set Your Password" : "Change Password"}
            </h1>
            <p className="text-sm text-gray-500 mt-1">
              {forced
                ? "You're signing in with a temporary password. Choose your own before continuing."
                : "Enter your current password, then choose a new one."}
            </p>
          </div>

          <form onSubmit={submit} className="space-y-4">
            <Input
              label="Current / Temporary Password"
              type="password"
              value={oldPassword}
              onChange={e => setOldPassword(e.target.value)}
              placeholder="Password you received"
              required
              autoFocus
            />
            <Input
              label="New Password"
              type="password"
              value={newPassword}
              onChange={e => setNewPassword(e.target.value)}
              placeholder="At least 6 characters"
              required
            />
            <Input
              label="Confirm New Password"
              type="password"
              value={confirm}
              onChange={e => setConfirm(e.target.value)}
              placeholder="Repeat the new password"
              required
            />
            <Button type="submit" loading={saving} className="w-full">
              {forced ? "Set Password & Continue" : "Update Password"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
