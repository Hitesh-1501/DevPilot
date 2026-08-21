import type { ReactNode } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import LandingPage from "../features/landing/pages/LandingPage";
import LoginPage from "../features/auth/pages/LoginPage";
import GitHubCallbackPage from "../features/auth/pages/GitHubCallbackPage";
import ConfigurationPage from "../features/onboarding/pages/ConfigurationPage";
import DashboardPage from "../features/dashboard/pages/DashboardPage";
import AppLayout from "../layouts/AppLayout";
import { ProtectedRoute } from "../routes";

function ProtectedShell({ children }: { children: ReactNode }) {
  return <ProtectedRoute><AppLayout>{children}</AppLayout></ProtectedRoute>;
}

function Placeholder({ title }: { title: string }) {
  return <section style={{ padding: 28 }}><h1>{title}</h1></section>;
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/auth/github/callback" element={<GitHubCallbackPage />} />
        <Route path="/onboarding/configuration" element={<ConfigurationPage />} />
        <Route path="/dashboard" element={<ProtectedShell><DashboardPage /></ProtectedShell>} />
        <Route path="/repositories" element={<ProtectedShell><Placeholder title="Repositories" /></ProtectedShell>} />
        <Route path="/issues" element={<ProtectedShell><Placeholder title="Issues" /></ProtectedShell>} />
        <Route path="/engineering-plan" element={<ProtectedShell><Placeholder title="AI Executions" /></ProtectedShell>} />
        <Route path="/reports" element={<ProtectedShell><Placeholder title="Reports" /></ProtectedShell>} />
        <Route path="/notifications" element={<ProtectedShell><Placeholder title="Notifications" /></ProtectedShell>} />
        <Route path="/settings" element={<ProtectedShell><Placeholder title="Settings" /></ProtectedShell>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
