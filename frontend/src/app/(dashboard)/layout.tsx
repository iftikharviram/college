"use client"

import { useState, useEffect } from "react"
import { usePathname } from "next/navigation"
import { useAuth } from "@/lib/auth"
import { Sidebar } from "@/components/layout/sidebar"
import { Header } from "@/components/layout/header"
import { Spinner } from "@/components/ui/spinner"
import { AiAssistant } from "@/components/ai/ai-assistant"

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const { isAuthenticated, loading, user } = useAuth()
  const pathname = usePathname()

  useEffect(() => {
    if (!loading && !isAuthenticated) {
      window.location.href = "/login"
    }
  }, [loading, isAuthenticated])

  // A temporary password only opens the change-password screen: everything
  // else (data pages, sidebar, API calls) stays locked until it is replaced.
  useEffect(() => {
    if (loading || !isAuthenticated) return
    if (user?.must_change_password && pathname !== "/change-password") {
      window.location.href = "/change-password"
    }
  }, [loading, isAuthenticated, user?.must_change_password, pathname])

  if (loading) return <Spinner />
  if (!isAuthenticated) return null

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="flex-1 min-w-0 flex flex-col overflow-hidden">
        <Header onMenuClick={() => setSidebarOpen(true)} />
        <main className="flex-1 min-h-0 overflow-y-auto p-4 lg:p-6 bg-gray-50">
          {children}
        </main>
      </div>
      <AiAssistant />
    </div>
  )
}
