"use client"

import { useEffect } from "react"
import { useRouter } from "next/navigation"
import { useAuth } from "@/lib/auth"
import { Card, CardContent } from "@/components/ui/card"
import Button from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { GraduationCap, ShieldCheck, LogOut, ArrowRight } from "lucide-react"

const ROLE_ICONS: Record<string, typeof ShieldCheck> = {
  Admin: ShieldCheck,
  Teacher: GraduationCap,
}

/**
 * Shown right after login when the account holds SEVERAL roles (e.g. Teacher
 * AND Exam Officer): pick which portal to enter first. The other roles'
 * permissions stay active either way - this only chooses the landing page,
 * and can be revisited by logging out and back in.
 */
export default function SelectRolePage() {
  const router = useRouter()
  const { user, loading, roles, setActiveRole, logout } = useAuth()

  useEffect(() => {
    if (loading) return
    if (!user) {
      router.replace("/login")
      return
    }
    if (user.must_change_password) {
      router.replace("/change-password")
      return
    }
    // Single role = no choice to make.
    if (roles.length <= 1) router.replace("/dashboard")
  }, [loading, user, roles.length, router])

  if (loading || !user || roles.length <= 1) return <Spinner />

  function pick(roleId: number, roleName: string) {
    setActiveRole(roleId)
    router.push(roleName === "Student" ? "/profile" : "/dashboard")
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 via-white to-indigo-50 p-4">
      <div className="w-full max-w-2xl">
        <div className="text-center mb-8">
          <div className="inline-flex p-3 bg-blue-100 rounded-2xl mb-3">
            <ShieldCheck className="w-8 h-8 text-blue-600" />
          </div>
          <h1 className="text-2xl font-bold">Choose Your Portal</h1>
          <p className="text-sm text-gray-500 mt-1">
            Hi {user.first_name} - your account holds {roles.length} roles. Which workspace do you want to open first?
          </p>
        </div>

        <div className="grid sm:grid-cols-2 gap-4">
          {roles.map(role => {
            const Icon = ROLE_ICONS[role.name] ?? ShieldCheck
            return (
              <Card key={role.id} className="hover:shadow-lg transition-shadow cursor-pointer group"
                onClick={() => pick(role.id, role.name)}>
                <CardContent className="py-6">
                  <div className="flex items-center gap-4">
                    <div className="p-3 bg-indigo-50 rounded-xl group-hover:bg-indigo-100 transition-colors">
                      <Icon className="w-6 h-6 text-indigo-600" />
                    </div>
                    <div className="flex-1">
                      <h3 className="font-semibold">{role.name}</h3>
                      <p className="text-xs text-gray-500 line-clamp-2">
                        {role.description || `${role.permissions?.length ?? 0} permissions`}
                      </p>
                    </div>
                    <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-indigo-600 transition-colors" />
                  </div>
                </CardContent>
              </Card>
            )
          })}
        </div>

        <div className="text-center mt-6">
          <Button variant="ghost" onClick={logout}>
            <LogOut className="w-4 h-4 mr-2" /> Sign out
          </Button>
        </div>
      </div>
    </div>
  )
}
