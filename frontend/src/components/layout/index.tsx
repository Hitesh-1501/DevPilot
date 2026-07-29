import React from 'react'

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className="flex min-h-screen bg-gray-50">
    <aside className="w-64 border-r border-gray-200 bg-white p-4">
      <nav className="space-y-2">
        <a href="/" className="block px-4 py-2 rounded-md hover:bg-gray-100">
          Dashboard
        </a>
        <a href="/repositories" className="block px-4 py-2 rounded-md hover:bg-gray-100">
          Repositories
        </a>
        <a href="/issues" className="block px-4 py-2 rounded-md hover:bg-gray-100">
          Issues
        </a>
      </nav>
    </aside>
    <main className="flex-1 p-8">{children}</main>
  </div>
)

export const Header: React.FC<{ title: string }> = ({ title }) => (
  <header className="border-b border-gray-200 bg-white px-8 py-6">
    <h1 className="text-3xl font-bold text-gray-900">{title}</h1>
  </header>
)
