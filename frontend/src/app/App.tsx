import { useState } from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { Layout, Header } from '../components/layout'
import { Button } from '../components/ui'
import { useAppStore } from '../store'
import '../styles/App.css'

// Feature pages (to be implemented)
const Dashboard = () => <div><h2>Dashboard</h2></div>
const Repositories = () => <div><h2>Repositories</h2></div>
const Issues = () => <div><h2>Issues</h2></div>
const EngineeredPlan = () => <div><h2>Engineering Plan</h2></div>
const Reports = () => <div><h2>Reports</h2></div>

function App() {
  const [count, setCount] = useState(0)
  const { isAuthenticated, setAuthenticated } = useAppStore()

  return (
    <BrowserRouter>
      <Layout>
        <div className="space-y-6">
          <Header title="DevPilot" />
          
          {!isAuthenticated ? (
            <div className="flex flex-col items-center justify-center space-y-4 py-12">
              <h2 className="text-2xl font-bold">Welcome to DevPilot</h2>
              <p className="text-gray-600">AI-powered Engineering Execution Platform</p>
              <Button onClick={() => setAuthenticated(true)}>
                Login with GitHub
              </Button>
            </div>
          ) : (
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/repositories" element={<Repositories />} />
              <Route path="/issues" element={<Issues />} />
              <Route path="/engineering-plan" element={<EngineeredPlan />} />
              <Route path="/reports" element={<Reports />} />
            </Routes>
          )}

          <div className="mt-8 p-4 text-center">
            <p className="mb-4">Counter: {count}</p>
            <Button onClick={() => setCount(count + 1)}>
              Increment
            </Button>
          </div>
        </div>
      </Layout>
    </BrowserRouter>
  )
}

export default App
