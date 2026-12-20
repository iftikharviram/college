"use client"

import { Menu, LogOut, User } from "lucide-react"
import { useAuth } from "@/lib/auth"
import { NotificationsBell } from "@/components/layout/notifications-bell"

interface HeaderProps {
  onMenuClick: () => void
}

export function Header({ onMenuClick }: HeaderProps) {
  const { user, logout } = useAuth()
  const isStudent = !!user && !user.is_superuser && user.role?.name === "Student"

  return (
    <header className="sticky top-0 z-30 bg-white border-b border-gray-200 px-4 lg:px-6 py-3">
      <div className="flex items-center justify-between">
        <button onClick={onMenuClick} className="p-2 rounded-lg hover:bg-gray-100 lg:hidden cursor-pointer">
          <Menu className="w-5 h-5" />
        </button>

        <div className="hidden lg:block" />

        <div className="flex items-center gap-4">
          {!isStudent && <NotificationsBell />}
          <div className="flex items-center gap-2 text-sm">
            <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center">
              <User className="w-4 h-4 text-blue-600" />
            </div>
            <div className="hidden sm:block">
              <p className="font-medium text-gray-900">{user?.username || "User"}</p>
              <p className="text-xs text-gray-500">{user?.role?.name || "Staff"}</p>
            </div>
          </div>
          <button
            onClick={logout}
            className="p-2 text-gray-400 hover:text-gray-600 rounded-lg hover:bg-gray-100 cursor-pointer"
            title="Logout"
          >
            <LogOut className="w-5 h-5" />
          </button>
        </div>
      </div>
    </header>
  )
}
