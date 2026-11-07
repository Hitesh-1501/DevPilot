import type { PropsWithChildren } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { ProtectedConnectivityGate } from "../features/auth/components/ProtectedConnectivityGate";
import { useAuthStore } from "../features/auth/store/authStore";

export default function ProtectedRoute({ children }: PropsWithChildren) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const signedOut = useAuthStore((state) => state.signedOut);
  const location = useLocation();

  if (!isAuthenticated) {
    // A deliberate "Log Out" goes back to the landing page. Anything
    // else (never signed in, or an expired session) goes to login.
    if (signedOut) {
      return <Navigate to="/" replace />;
    }

    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return <ProtectedConnectivityGate>{children}</ProtectedConnectivityGate>;
}
