import type { ReactNode } from "react";

import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import LandingPage from "../features/landing/pages/LandingPage";

import LoginPage from "../features/auth/pages/LoginPage";
import GitHubCallbackPage from "../features/auth/pages/GitHubCallbackPage";

import ConfigurationPage from "../features/onboarding/pages/ConfigurationPage";
import RepositoryAccessPage from "../features/onboarding/pages/RepositoryAccessPage";
import PermissionsPage from "../features/onboarding/pages/PermissionsPage";
import ProjectConfigurationPage from "../features/onboarding/pages/ProjectConfigurationPage";
import ReadyPage from "../features/onboarding/pages/ReadyPage";

import DashboardPage from "../features/dashboard/pages/DashboardPage";

import AppLayout from "../layouts/AppLayout";
import { ProtectedRoute } from "../routes";

function ProtectedShell({ children }: { children: ReactNode }) {
  return (
    <ProtectedRoute>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

function ProtectedOnboarding({
  children,
}: {
  children: ReactNode;
}) {
  return <ProtectedRoute>{children}</ProtectedRoute>;
}

function Placeholder({ title }: { title: string }) {
  return (
    <section style={{ padding: 28 }}>
      <h1>{title}</h1>
    </section>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>

        {/* Public routes */}
        <Route path="/" element={<LandingPage />} />

        <Route path="/login" element={<LoginPage />} />

        <Route
          path="/auth/github/callback"
          element={<GitHubCallbackPage />}
        />

        {/* Onboarding */}
        <Route
          path="/onboarding/configuration"
          element={
            <ProtectedOnboarding>
              <ConfigurationPage />
            </ProtectedOnboarding>
          }
        />

        <Route
          path="/onboarding/repository-access"
          element={
            <ProtectedOnboarding>
              <RepositoryAccessPage />
            </ProtectedOnboarding>
          }
        />

        <Route
          path="/onboarding/repository-permissions"
          element={
            <ProtectedOnboarding>
              <PermissionsPage />
            </ProtectedOnboarding>
          }
        />

        <Route
          path="/onboarding/project-configuration"
          element={
            <ProtectedOnboarding>
              <ProjectConfigurationPage />
            </ProtectedOnboarding>
          }
        />

        <Route
          path="/onboarding/ready"
          element={
            <ProtectedOnboarding>
              <ReadyPage />
            </ProtectedOnboarding>
          }
        />

        {/* Application */}
        <Route
          path="/dashboard"
          element={
            <ProtectedShell>
              <DashboardPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/repositories"
          element={
            <ProtectedShell>
              <Placeholder title="Repositories" />
            </ProtectedShell>
          }
        />

        <Route
          path="/issues"
          element={
            <ProtectedShell>
              <Placeholder title="Issues" />
            </ProtectedShell>
          }
        />

        <Route
          path="/engineering-plan"
          element={
            <ProtectedShell>
              <Placeholder title="AI Executions" />
            </ProtectedShell>
          }
        />

        <Route
          path="/reports"
          element={
            <ProtectedShell>
              <Placeholder title="Reports" />
            </ProtectedShell>
          }
        />

        <Route
          path="/notifications"
          element={
            <ProtectedShell>
              <Placeholder title="Notifications" />
            </ProtectedShell>
          }
        />

        <Route
          path="/settings"
          element={
            <ProtectedShell>
              <Placeholder title="Settings" />
            </ProtectedShell>
          }
        />

        {/* Fallback */}
        <Route
          path="*"
          element={<Navigate to="/" replace />}
        />

      </Routes>
    </BrowserRouter>
  );
}

export default App;