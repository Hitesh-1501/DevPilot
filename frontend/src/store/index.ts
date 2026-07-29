import { create } from 'zustand'

interface AppState {
  user: { id: string; name: string; email: string } | null
  setUser: (user: AppState['user']) => void
  isAuthenticated: boolean
  setAuthenticated: (value: boolean) => void
}

export const useAppStore = create<AppState>((set) => ({
  user: null,
  setUser: (user) => set({ user }),
  isAuthenticated: false,
  setAuthenticated: (value) => set({ isAuthenticated: value }),
}))
