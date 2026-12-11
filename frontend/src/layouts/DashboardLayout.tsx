
import { useState } from 'react'
import { Outlet } from 'react-router-dom'

import Sidebar from '../components/Sidebar'
import Header from '../components/Header'

export default function DashboardLayout() {

  const [sidebarOpen, setSidebarOpen] =
    useState(false)

  return (

    <div className="min-h-screen bg-slate-950 text-white">

      {sidebarOpen && (

        <button
          aria-label="Close navigation overlay"
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-40 bg-black/60 lg:hidden"
        />

      )}

      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="min-w-0 lg:ml-64">

        <Header
          onMenuClick={() => setSidebarOpen(true)}
        />

        <main className="min-h-[calc(100vh-80px)] min-w-0 overflow-x-hidden p-4 sm:p-6">

          <div className="mx-auto max-w-[1800px]">

            <Outlet />

          </div>

        </main>

      </div>

    </div>

  )
}
