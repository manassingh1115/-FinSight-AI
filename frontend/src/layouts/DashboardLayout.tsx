
import { useState } from 'react'
import { Outlet } from 'react-router-dom'

import Sidebar from '../components/Sidebar'
import Header from '../components/Header'

export default function DashboardLayout() {

  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <div className="min-h-screen bg-[#080d17]">

      <div className="fixed inset-y-0 left-0 z-40 hidden lg:block">
        <Sidebar />
      </div>

      {menuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">

          <button
            className="absolute inset-0 bg-black/70"
            onClick={() => setMenuOpen(false)}
            aria-label="Close navigation"
          />

          <div className="relative h-full w-64">
            <Sidebar
              onClose={() => setMenuOpen(false)}
            />
          </div>

        </div>
      )}

      <div className="min-h-screen lg:ml-64">

        <Header
          onMenuClick={() => setMenuOpen(true)}
        />

        <main className="p-4 md:p-7">
          <Outlet />
        </main>

      </div>

    </div>
  )
}
