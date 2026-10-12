import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { LogOut, Settings } from "lucide-react";
import { FaGithub as Github } from "react-icons/fa";
import { getApiErrorMessage } from "../../../api/errorMessage";
import { useProfileStore } from "../../auth/store/profileStore";
import { signOut } from "../../auth/utils/signOut";
import { getSettings, type SettingsData } from "../api/applicationApi";
import "../styles/application.css";

export default function SettingsPage() {
  const navigate = useNavigate();
  const profile = useProfileStore((state) => state.profile);
  const [data, setData] = useState<SettingsData | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);
  useEffect(() => { setError(null); void getSettings().then(setData).catch((reason) => setError(getApiErrorMessage(reason, "Settings are unavailable."))); }, [retryKey]);
  return <div className="application-page"><header className="application-heading"><div><h1><Settings size={22} /> Settings</h1><p>Account, GitHub connection, and persisted repository configuration.</p></div></header>
    {error && <div className="application-error" role="alert">{error}<button onClick={() => setRetryKey((value) => value + 1)}>Try again</button></div>}
    <div className="settings-grid"><section className="application-panel"><h2>Account</h2><dl><div><dt>Username</dt><dd>{profile?.username ?? "Unavailable"}</dd></div><div><dt>Email</dt><dd>{profile?.email ?? "Unavailable"}</dd></div><div><dt>Member since</dt><dd>{profile ? new Date(profile.created_at).toLocaleDateString() : "Unavailable"}</dd></div></dl><Link to="/profile">View profile</Link></section>
      <section className="application-panel"><h2><Github size={18} /> GitHub connection</h2><dl><div><dt>Status</dt><dd>{data?.github_connected ? "Connected" : "Not connected"}</dd></div><div><dt>GitHub user</dt><dd>{data?.github_username ?? "Unavailable"}</dd></div><div><dt>Connected</dt><dd>{data?.github_connected_at ? new Date(data.github_connected_at).toLocaleString() : "Unavailable"}</dd></div></dl></section></div>
    <section className="application-panel"><h2>Repository configuration</h2>{!data ? <p>Loading configuration…</p> : data.repositories.length === 0 ? <p>No persisted repositories are available.</p> : <div className="settings-repositories">{data.repositories.map((repository) => <article key={repository.id}><div><strong>{repository.full_name}</strong><span>Configured branch: {repository.configured_branch ?? "Not configured"}</span></div><Link to={`/repositories/${repository.id}/settings`}>Manage</Link></article>)}</div>}</section>
    <section className="application-panel application-danger"><h2>Session</h2><p>Logging out revokes the current refresh session and clears account-specific browser state.</p><button onClick={() => { void signOut(); navigate("/", { replace: true }); }}><LogOut size={16} /> Log out</button></section>
  </div>;
}
