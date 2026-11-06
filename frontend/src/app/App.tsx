import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";

import LandingPage from "../features/landing/pages/LandingPage";
import LoginPage from "../features/auth/pages/LoginPage";
import GitHubCallbackPage from "../features/auth/pages/GitHubCallbackPage";

import ConfigurationPage from "../features/onboarding/pages/ConfigurationPage";
import RepositoryAccessPage from "../features/onboarding/pages/RepositoryAccessPage";
import PermissionsPage from "../features/onboarding/pages/PermissionsPage";
import ProjectConfigurationPage from "../features/onboarding/pages/ProjectConfigurationPage";
import ReadyPage from "../features/onboarding/pages/ReadyPage";

import DashboardPage from "../features/dashboard/pages/DashboardPage";
import { SplashScreen } from "../features/splash/pages/SplashScreen";
import {
  hasSeenSplash,
  markSplashSeen,
} from "../features/splash/utils/splashSession";

import IssuesListPage from "../features/issues/pages/IssuesListPage";
import IssueDetailPage from "../features/issues/pages/IssueDetailPage";
import AIAnalysisPage from "../features/issues/pages/AIAnalysisPage";
import EngineeringPlanPage from "../features/issues/pages/EngineeringPlanPage";
import RepositoriesPage from "../features/repositories/pages/RepositoriesPage";
import RepositoryDetailsPage from "../features/repositories/pages/RepositoryDetailsPage";

import WorkflowPage from "../features/workflow/pages/WorkflowPage";
import WorkflowsListPage from "../features/workflow/pages/WorkflowsListPage";
import ReportsPage from "../features/application/pages/ReportsPage";
import ReportDetailsPage from "../features/application/pages/ReportDetailsPage";
import NotificationsPage from "../features/application/pages/NotificationsPage";
import SettingsPage from "../features/application/pages/SettingsPage";
import ProfilePage from "../features/application/pages/ProfilePage";
import KnowledgeBasePage from "../features/knowledge/pages/KnowledgeBasePage";

import AppLayout from "../layouts/AppLayout";
import { ProtectedRoute } from "../routes";
import { useAuthStore } from "../features/auth/store/authStore";
import { Sparkles } from "lucide-react";
import "../styles/product-ui.css";
import "../styles/repository-issue-pages.css";

// How long the splash screen stays up on initial app load, in ms.
const SPLASH_DURATION = 2200;
// How long before the end of SPLASH_DURATION the fade-out starts.
const SPLASH_FADE_OUT = 320;

function ProtectedShell({
  children,
  showAnalyzeAction = false,
}: {
  children: ReactNode;
  showAnalyzeAction?: boolean;
}) {
  const navigate = useNavigate();

  return (
    <ProtectedRoute>
      <AppLayout
        headerAction={
          showAnalyzeAction
            ? {
                label: "Analyze Issue",
                icon: <Sparkles size={16} aria-hidden="true" />,
                onClick: () => navigate("/issues"),
              }
            : undefined
        }
      >
        {children}
      </AppLayout>
    </ProtectedRoute>
  );
}

function ProtectedOnboarding({ children }: { children: ReactNode }) {
  return <ProtectedRoute>{children}</ProtectedRoute>;
}

/**
 * The "/" route: if the user is already signed in, skip the landing
 * page entirely and go straight to the dashboard. Otherwise show the
 * landing page as usual.
 */
function HomeRoute() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const acknowledgeSignOut = useAuthStore((state) => state.acknowledgeSignOut);

  // Landing here is where a deliberate "Log Out" ends up. Once it has,
  // forget the flag so later signed-out visits to protected pages go to
  // the login screen as usual.
  useEffect(() => {
    if (!isAuthenticated) {
      acknowledgeSignOut();
    }
  }, [isAuthenticated, acknowledgeSignOut]);

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  return <LandingPage />;
}

function RouteScrollTop() {
  const { pathname } = useLocation();

  useEffect(() => {
    window.scrollTo({ top: 0, left: 0 });
  }, [pathname]);

  return null;
}

function AppRoutes() {
  return (
    <BrowserRouter>
      <RouteScrollTop />
      <Routes>
        {/* Public */}
        <Route path="/" element={<HomeRoute />} />

        <Route path="/login" element={<LoginPage />} />

        <Route path="/auth/github/callback" element={<GitHubCallbackPage />} />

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
              <RepositoriesPage />
            </ProtectedShell>
          }
        />

        {[
          "/repositories/:repositoryId",
          "/repositories/:repositoryId/branches",
          "/repositories/:repositoryId/settings",
        ].map((path) => (
          <Route
            key={path}
            path={path}
            element={
              <ProtectedShell>
                <RepositoryDetailsPage />
              </ProtectedShell>
            }
          />
        ))}

        <Route
          path="/repositories/:repositoryId/issues"
          element={
            <ProtectedShell>
              <IssuesListPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/issues"
          element={
            <ProtectedShell>
              <IssuesListPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/issues/:repositoryId/:issueNumber"
          element={
            <ProtectedShell>
              <IssueDetailPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/issues/:repositoryId/:issueNumber/analysis"
          element={
            <ProtectedShell showAnalyzeAction>
              <AIAnalysisPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/issues/:repositoryId/:issueNumber/engineering-plan"
          element={
            <ProtectedShell showAnalyzeAction>
              <EngineeringPlanPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/issues/:repositoryId/:issueNumber/workflow"
          element={
            <ProtectedShell showAnalyzeAction>
              <WorkflowPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/engineering-plan"
          element={
            <ProtectedShell>
              <WorkflowsListPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/reports"
          element={
            <ProtectedShell>
              <ReportsPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/reports/:runId"
          element={
            <ProtectedShell>
              <ReportDetailsPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/knowledge"
          element={
            <ProtectedShell>
              <KnowledgeBasePage />
            </ProtectedShell>
          }
        />

        <Route
          path="/notifications"
          element={
            <ProtectedShell>
              <NotificationsPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/settings"
          element={
            <ProtectedShell>
              <SettingsPage />
            </ProtectedShell>
          }
        />

        <Route
          path="/profile"
          element={
            <ProtectedShell>
              <ProfilePage />
            </ProtectedShell>
          }
        />

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

function App() {
  // The splash only plays on the first load of a browser session. See
  // splashSession.ts for why a plain useState(true) replayed it on
  // every full-page navigation (OAuth round-trip, session redirect...).
  const [showSplash, setShowSplash] = useState(() => !hasSeenSplash());
  const [isSplashLeaving, setIsSplashLeaving] = useState(false);

  useEffect(() => {
    if (!showSplash) return;

    markSplashSeen();

    const fadeTimer = window.setTimeout(() => {
      setIsSplashLeaving(true);
    }, SPLASH_DURATION - SPLASH_FADE_OUT);

    const hideTimer = window.setTimeout(() => {
      setShowSplash(false);
    }, SPLASH_DURATION);

    return () => {
      window.clearTimeout(fadeTimer);
      window.clearTimeout(hideTimer);
    };
    // Runs once on mount: showSplash only ever flips true -> false.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (showSplash) {
    return <SplashScreen isLeaving={isSplashLeaving} />;
  }

  return <AppRoutes />;
}

export default App;
