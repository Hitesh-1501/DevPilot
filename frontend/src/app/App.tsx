import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import LoginPage from "../features/auth/pages/LoginPage";
import GitHubCallbackPage from "../features/auth/pages/GitHubCallbackPage";
import GitHubConnectedPage from "../features/onboarding/pages/GitHubConnectedPage";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />

        <Route path="/login" element={<LoginPage />} />

        <Route path="/auth/github/callback" element={<GitHubCallbackPage />} />

        <Route
          path="/onboarding/github-connected"
          element={<GitHubConnectedPage />}
        />

        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
