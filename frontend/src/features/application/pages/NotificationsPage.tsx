import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, CheckCheck } from "lucide-react";
import { getApiErrorMessage } from "../../../api/errorMessage";
import { getNotifications, markAllNotificationsRead, markNotificationRead, type NotificationsResponse } from "../api/applicationApi";
import "../styles/application.css";

export default function NotificationsPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<NotificationsResponse | null>(null);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => { setLoading(true); setError(null); try { setData(await getNotifications({ unread_only: unreadOnly, per_page: 50 })); } catch (reason) { setError(getApiErrorMessage(reason, "Notifications are unavailable.")); } finally { setLoading(false); } }, [unreadOnly]);
  useEffect(() => { void load(); }, [load]);
  const open = async (id: string, url: string | null) => { await markNotificationRead(id); window.dispatchEvent(new Event("devpilot:notifications-changed")); if (url) navigate(url); else await load(); };
  const readAll = async () => { await markAllNotificationsRead(); window.dispatchEvent(new Event("devpilot:notifications-changed")); await load(); };
  return <div className="application-page"><header className="application-heading"><div><h1><Bell size={22} /> Notifications</h1><p>Plan decisions and workflow outcomes recorded by DevPilot.</p></div><button disabled={!data?.unread_count} onClick={() => void readAll()}><CheckCheck size={16} /> Mark all read</button></header>
    <div className="notification-toolbar"><div><strong>{data ? `${data.unread_count} unread` : "Notifications"}</strong><span>Open a notification to view its related record.</span></div><label className="application-toggle"><input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} /> Unread only</label></div>
    {error && <div className="application-error" role="alert">{error}<button onClick={() => void load()}>Try again</button></div>}
    {loading ? <div className="application-state">Loading notifications…</div> : !data?.notifications.length ? <div className="application-state"><Bell size={30} /><h2>No notifications</h2><p>Supported plan and workflow events will appear here.</p></div> : <ul className="notification-list">{data.notifications.map((item) => <li key={item.id} className={item.is_read ? "" : "is-unread"}><button onClick={() => void open(item.id, item.resource_url)}><span className="notification-dot" /><div><strong>{item.title}</strong><p>{item.message}</p><time>{new Date(item.created_at).toLocaleString()}</time></div></button></li>)}</ul>}
  </div>;
}
