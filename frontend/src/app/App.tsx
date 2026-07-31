import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Layout, Header } from "../components/layout";

// Placeholder pages
const Dashboard = () => <div><h2>Dashboard</h2></div>;
const Repositories = () => <div><h2>Repositories</h2></div>;
const Issues = () => <div><h2>Issues</h2></div>;
const EngineeringPlan = () => <div><h2>Engineering Plan</h2></div>;
const Reports = () => <div><h2>Reports</h2></div>;

function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Header title="DevPilot AI" />

        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/repositories" element={<Repositories />} />
          <Route path="/issues" element={<Issues />} />
          <Route path="/engineering-plan" element={<EngineeringPlan />} />
          <Route path="/reports" element={<Reports />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}

export default App;