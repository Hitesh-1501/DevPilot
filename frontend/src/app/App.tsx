import type { ReactNode } from "react";
import { lazy, Suspense, useEffect, useState } from "react";
import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation, useNavigate } from "react-router-dom";

const LandingPage = lazy(() => import("../features/landing/pages/LandingPage"));
const LoginPage = lazy(() => import("../features/auth/pages/LoginPage"));
const GitHubCallbackPage = lazy(() => import("../features/auth/pages/GitHubCallbackPage"));
const ConfigurationPage = lazy(() => import("../features/onboarding/pages/ConfigurationPage"));
const RepositoryAccessPage = lazy(() => import("../features/onboarding/pages/RepositoryAccessPage"));
const PermissionsPage = lazy(() => import("../features/onboarding/pages/PermissionsPage"));
const ProjectConfigurationPage = lazy(() => import("../features/onboarding/pages/ProjectConfigurationPage"));
const ReadyPage = lazy(() => import("../features/onboarding/pages/ReadyPage"));
const DashboardPage = lazy(() => import("../features/dashboard/pages/DashboardPage"));
import { SplashScreen } from "../features/splash/pages/SplashScreen";
import {
  hasSeenSplash,
  markSplashSeen,
} from "../features/splash/utils/splashSession";

const IssuesListPage = lazy(() => import("../features/issues/pages/IssuesListPage"));
const IssueDetailPage = lazy(() => import("../features/issues/pages/IssueDetailPage"));
const AIAnalysisPage = lazy(() => import("../features/issues/pages/AIAnalysisPage"));
const EngineeringPlanPage = lazy(() => import("../features/issues/pages/EngineeringPlanPage"));
const RepositoriesPage = lazy(() => import("../features/repositories/pages/RepositoriesPage"));
const RepositoryDetailsPage = lazy(() => import("../features/repositories/pages/RepositoryDetailsPage"));
const WorkflowPage = lazy(() => import("../features/workflow/pages/WorkflowPage"));
const WorkflowsListPage = lazy(() => import("../features/workflow/pages/WorkflowsListPage"));
const ReportsPage = lazy(() => import("../features/application/pages/ReportsPage"));
const ReportDetailsPage = lazy(() => import("../features/application/pages/ReportDetailsPage"));
const NotificationsPage = lazy(() => import("../features/application/pages/NotificationsPage"));
const SettingsPage = lazy(() => import("../features/application/pages/SettingsPage"));
const ProfilePage = lazy(() => import("../features/application/pages/ProfilePage"));
const KnowledgeBasePage = lazy(() => import("../features/knowledge/pages/KnowledgeBasePage"));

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

function ProtectedAppShell() {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const showAnalyzeAction = /^\/issues\/[^/]+\/[^/]+\/(analysis|engineering-plan|workflow)$/.test(pathname);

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
        <Suspense fallback={<RouteLoadingFallback withinShell />}>
          <Outlet />
        </Suspense>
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
      <Suspense fallback={<RouteLoadingFallback />}>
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

        {/* Application: one persistent protected shell owns session/connectivity
            validation while lazy destination chunks use an in-shell fallback. */}
        <Route element={<ProtectedAppShell />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/repositories" element={<RepositoriesPage />} />
          {[
            "/repositories/:repositoryId",
            "/repositories/:repositoryId/branches",
            "/repositories/:repositoryId/settings",
          ].map((path) => <Route key={path} path={path} element={<RepositoryDetailsPage />} />)}
          <Route path="/repositories/:repositoryId/issues" element={<IssuesListPage />} />
          <Route path="/issues" element={<IssuesListPage />} />
          <Route path="/issues/:repositoryId/:issueNumber" element={<IssueDetailPage />} />
          <Route path="/issues/:repositoryId/:issueNumber/analysis" element={<AIAnalysisPage />} />
          <Route path="/issues/:repositoryId/:issueNumber/engineering-plan" element={<EngineeringPlanPage />} />
          <Route path="/issues/:repositoryId/:issueNumber/workflow" element={<WorkflowPage />} />
          <Route path="/engineering-plan" element={<WorkflowsListPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/reports/:runId" element={<ReportDetailsPage />} />
          <Route path="/knowledge" element={<KnowledgeBasePage />} />
          <Route path="/notifications" element={<NotificationsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/profile" element={<ProfilePage />} />
        </Route>

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}

function RouteLoadingFallback({ withinShell = false }: { withinShell?: boolean }) {
  return (
    <main className={`route-loading${withinShell ? " route-loading--page" : ""}`} role="status" aria-live="polite">
      <span className="route-loading__mark" aria-hidden="true" />
      <span>Loading DevPilot…</span>
    </main>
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
