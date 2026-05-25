import { Link, useLocation } from 'react-router-dom'
import { Database, Plus, LayoutDashboard } from 'lucide-react'

export const Sidebar = () => {
  const location = useLocation()

  const links = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/migrations/new', label: 'New Migration', icon: Plus },
  ]

  return (
    <aside className="w-64 bg-gray-900 text-white flex flex-col">
      <div className="p-5 border-b border-gray-800">
        <div className="flex items-center gap-2">
          <Database className="text-blue-400" size={24} />
          <div>
            <h1 className="font-bold text-sm">ERP Migration Tool</h1>
            <p className="text-[10px] text-gray-400">D365 F&O</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 p-3 space-y-1">
        {links.map((link) => {
          const Icon = link.icon
          const active = location.pathname === link.to
          return (
            <Link
              key={link.to}
              to={link.to}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                active
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-300 hover:bg-gray-800 hover:text-white'
              }`}
            >
              <Icon size={18} />
              {link.label}
            </Link>
          )
        })}
      </nav>

      <div className="p-3 border-t border-gray-800">
        <div className="flex items-center gap-2 px-3 py-2 text-gray-500 text-xs">
          <Database size={14} />
          <span>Adapter Framework v1.0</span>
        </div>
      </div>
    </aside>
  )
}