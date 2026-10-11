import { UserRound } from "lucide-react";
import { FaGithub as Github } from "react-icons/fa";
import { Link } from "react-router-dom";
import { useProfileStore } from "../../auth/store/profileStore";
import "../styles/application.css";

export default function ProfilePage() {
  const profile = useProfileStore((state) => state.profile);
  const status = useProfileStore((state) => state.status);
  const ensureProfile = useProfileStore((state) => state.ensureProfile);

  return <div className="application-page">
    <header className="application-heading"><div><h1><UserRound size={22} /> Profile</h1><p>Your authenticated DevPilot and GitHub identity.</p></div></header>
    {status === "loading" ? <div className="application-state">Loading profile…</div> : !profile ? <div className="application-state"><h2>Profile unavailable</h2><p>Refresh the profile or sign in again.</p><button onClick={() => void ensureProfile()}>Try again</button></div> : <section className="profile-card">
      {profile.avatar_url ? <img src={profile.avatar_url} alt="" /> : <span className="profile-fallback">{profile.username[0]?.toUpperCase()}</span>}
      <div><h2>{profile.name ?? profile.username}</h2><p><Github size={15} /> @{profile.username}</p><dl><div><dt>Email</dt><dd>{profile.email}</dd></div><div><dt>Joined DevPilot</dt><dd>{new Date(profile.created_at).toLocaleDateString()}</dd></div><div><dt>Last login</dt><dd>{profile.last_login_at ? new Date(profile.last_login_at).toLocaleString() : "Unavailable"}</dd></div></dl><small>GitHub-managed identity fields are shown read-only.</small><Link to="/settings">Account settings</Link></div>
    </section>}
  </div>;
}
