import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import LandingPage from "../features/landing/pages/LandingPage";
import LoginPage from "../features/auth/pages/LoginPage";
import GitHubCallbackPage from "../features/auth/pages/GitHubCallbackPage";
import ConfigurationPage from "../features/onboarding/pages/ConfigurationPage";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />

        {/* Backend GitHub OAuth redirects here with ?code=... */}
        <Route
          path="/auth/github/callback"
          element={<GitHubCallbackPage />}
        />

        {/* Successful OAuth exchange lands here */}
        <Route
          path="/onboarding/configuration"
          element={<ConfigurationPage />}
        />

        <Route
          path="*"
          element={<Navigate to="/" replace />}
        />
      </Routes>
    </BrowserRouter>
  );
}

export default App;