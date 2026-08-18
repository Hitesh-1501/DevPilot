import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout, Header } from "../components/layout";
import { LandingPage } from "../features/landing";
import { ROUTES } from "../routes";
import { LoginPage } from "../features/auth";





const Dashboard = () => (
  <div>
    <h2>Dashboard</h2>
  </div>
);

const Repositories = () => (
  <div>
    <h2>Repositories</h2>
  </div>
);

const Issues = () => (
  <div>
    <h2>Issues</h2>
  </div>
);

const EngineeringPlan = () => (
  <div>
    <h2>Engineering Plan</h2>
  </div>
);

const Reports = () => (
  <div>
    <h2>Reports</h2>
  </div>
);

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public landing page */}
        <Route
          path={ROUTES.HOME}
          element={<LandingPage />}
        />

        <Route
          path={ROUTES.LOGIN}
          element={<LoginPage />}
        />

        {/* Dashboard */}
        <Route
          path={ROUTES.DASHBOARD}
          element={
            <Layout>
              <Header title="DevPilot AI" />
              <Dashboard />
            </Layout>
          }
        />

        {/* Repositories */}
        <Route
          path={ROUTES.REPOSITORIES}
          element={
            <Layout>
              <Header title="DevPilot AI" />
              <Repositories />
            </Layout>
          }
        />

        {/* Issues */}
        <Route
          path={ROUTES.ISSUES}
          element={
            <Layout>
              <Header title="DevPilot AI" />
              <Issues />
            </Layout>
          }
        />

        {/* Engineering Plan */}
        <Route
          path={ROUTES.ENGINEERING_PLAN}
          element={
            <Layout>
              <Header title="DevPilot AI" />
              <EngineeringPlan />
            </Layout>
          }
        />

        {/* Reports */}
        <Route
          path={ROUTES.REPORTS}
          element={
            <Layout>
              <Header title="DevPilot AI" />
              <Reports />
            </Layout>
          }
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;