import { useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent as ReactKeyboardEvent } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, BellRing, Check, CheckCheck, ChevronLeft, ChevronRight, CircleAlert, FileCheck2, FileText, GitPullRequest, Inbox, RefreshCw, RotateCcw, SlidersHorizontal, XCircle, type LucideIcon } from "lucide-react";
import { getApiErrorMessage } from "../../../api/errorMessage";
import emptyNotifications from "../../../assets/notifications-empty.svg";
import notificationHeaderIllustration from "../../../assets/notification-header-illustration.svg";
import { getNotifications, markAllNotificationsRead, markNotificationRead, type Notification, type NotificationsResponse } from "../api/applicationApi";
import { PremiumMetricCard } from "../components/PremiumMetricCard";
import { notificationCategory, notificationDateFrom, notificationOutcome, notificationTone, relativeNotificationTime, safeNotificationDestination, updateNotificationRead, type NotificationCategory, type NotificationTone } from "../utils/notificationPresentation";
import { rovingIndexForKey } from "../../../utils/keyboard";
import "../styles/application.css";

type DateRange = "all" | "7" | "30";
const tabs: Array<{ value: NotificationCategory; label: string }> = [
  { value: "all", label: "All" }, { value: "unread", label: "Unread" },
  { value: "workflow", label: "Workflow" }, { value: "plan", label: "Plan" },
  { value: "publication", label: "Publication" },
];
const notificationIcons: Record<NotificationTone | "plan" | "publication", LucideIcon> = {
  success: Check, failure: XCircle, warning: CircleAlert, info: Bell, plan: FileText, publication: GitPullRequest,
};

function NotificationIcon({ item }: { item: Notification }) {
  const category = notificationCategory(item.kind);
  const tone = notificationTone(item.kind);
  const Icon = category === "plan" ? notificationIcons.plan : category === "publication" ? notificationIcons.publication : notificationIcons[tone];
  return <span className={`notification-feed__icon is-${tone}`} aria-hidden="true"><Icon size={18} /></span>;
}

export default function NotificationsPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<NotificationsResponse | null>(null);
  const [activeTab, setActiveTab] = useState<NotificationCategory>("all");
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [dateRange, setDateRange] = useState<DateRange>("all");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [openingId, setOpeningId] = useState<string | null>(null);
  const [markingAll, setMarkingAll] = useState(false);
  const [actionNotice, setActionNotice] = useState<string | null>(null);
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const category = activeTab === "workflow" || activeTab === "plan" || activeTab === "publication" ? activeTab : undefined;
  const effectiveUnreadOnly = unreadOnly || activeTab === "unread";
  const dateFrom = useMemo(() => notificationDateFrom(dateRange), [dateRange]);

  const load = useCallback(async (announce = false) => {
    setLoading(true); setError(null); if (announce) setActionNotice(null);
    try { setData(await getNotifications({ unread_only: effectiveUnreadOnly || undefined, category, date_from: dateFrom, page, per_page: 20 })); if (announce) setActionNotice("Notifications refreshed."); }
    catch (reason) { setError(getApiErrorMessage(reason, "Notifications are unavailable.")); }
    finally { setLoading(false); }
  }, [category, dateFrom, effectiveUnreadOnly, page]);
  useEffect(() => { void load(false); }, [load]);

  const setTab = (value: NotificationCategory) => { setActiveTab(value); setPage(1); };
  const handleTabKey = (event: ReactKeyboardEvent<HTMLButtonElement>, current: number) => {
    const next = rovingIndexForKey(current, event.key, tabs.length);
    if (next === null) return;
    event.preventDefault();
    setTab(tabs[next].value);
    tabRefs.current[next]?.focus();
  };
  const open = async (item: Notification) => {
    if (openingId) return;
    const destination = safeNotificationDestination(item.resource_url);
    if (item.is_read) { if (destination) navigate(destination); return; }
    setOpeningId(item.id); setError(null);
    try {
      await markNotificationRead(item.id);
      setData((current) => current ? {
        ...current,
        notifications: effectiveUnreadOnly ? current.notifications.filter((entry) => entry.id !== item.id) : updateNotificationRead(current.notifications, item.id),
        unread_count: Math.max(0, current.unread_count - 1),
        summary: { ...current.summary, unread: Math.max(0, current.summary.unread - 1) },
      } : current);
      window.dispatchEvent(new Event("devpilot:notifications-changed"));
      if (destination) navigate(destination);
    } catch (reason) { setError(getApiErrorMessage(reason, "This notification could not be marked as read.")); }
    finally { setOpeningId(null); }
  };
  const readAll = async () => {
    if (markingAll || !data?.summary.unread) return;
    setMarkingAll(true); setError(null);
    try { await markAllNotificationsRead(); window.dispatchEvent(new Event("devpilot:notifications-changed")); await load(false); setActionNotice("All notifications marked as read."); }
    catch (reason) { setError(getApiErrorMessage(reason, "Notifications could not be marked as read.")); }
    finally { setMarkingAll(false); }
  };
  const resetFilters = () => { setActiveTab("all"); setUnreadOnly(false); setDateRange("all"); setPage(1); };
  const tabCount = (value: NotificationCategory) => {
    if (!data) return 0;
    if (value === "all") return data.summary.total;
    if (value === "unread") return data.summary.unread;
    return data.summary.categories[value] ?? 0;
  };
  const hasFilters = activeTab !== "all" || unreadOnly || dateRange !== "all";

  return <main className="application-page notifications-page">
    <header className="notifications-hero">
      <div className="notifications-hero__title"><span><BellRing size={27} /></span><div><h1>Notifications</h1><p>Follow plan decisions, workflow outcomes and publication updates.</p></div></div>
      <div className="notifications-hero__art"><img src={notificationHeaderIllustration} alt="" /><span><strong>Saved activity</strong><small>Persisted DevPilot events</small></span></div>
    </header>
    {error && <div className="application-error notifications-error" role="alert"><span><strong>Notifications need attention</strong>{error}{data && <small>Previously loaded notifications remain available below.</small>}</span><button onClick={() => void load()}>Try again</button></div>}
    {actionNotice && <div className="application-action-toast" role="status" aria-live="polite"><Check size={15} aria-hidden="true" /><span>{actionNotice}</span></div>}
    <section className="notifications-metrics" aria-label="Notification summary">
      <PremiumMetricCard icon={Bell} label="Total" value={data?.summary.total ?? "—"} helper="Persisted notifications" tone="blue" />
      <PremiumMetricCard icon={BellRing} label="Unread" value={data?.summary.unread ?? "—"} helper="Waiting for review" tone="violet" />
      <PremiumMetricCard icon={CircleAlert} label="Failures" value={data?.summary.failures ?? "—"} helper="Saved failed outcomes" tone="red" />
      <PremiumMetricCard icon={FileCheck2} label="Approvals" value={data?.summary.approvals ?? "—"} helper="Approved plans" tone="green" />
    </section>
    <section className="notifications-toolbar" aria-label="Notification views">
      <div className="notifications-tabs" role="tablist" aria-label="Notification category">{tabs.map((tab, index) => <button id={`notification-tab-${tab.value}`} ref={(node) => { tabRefs.current[index] = node; }} key={tab.value} type="button" role="tab" aria-selected={activeTab === tab.value} aria-controls="notification-feed-panel" tabIndex={activeTab === tab.value ? 0 : -1} onKeyDown={(event) => handleTabKey(event, index)} onClick={() => setTab(tab.value)}>{tab.label}<span>{tabCount(tab.value)}</span></button>)}</div>
      <button className="notifications-read-all" disabled={markingAll || !data?.summary.unread} onClick={() => void readAll()}>{markingAll ? <RefreshCw className="is-spinning" size={15} /> : <CheckCheck size={15} />}{markingAll ? "Updating…" : "Mark all read"}</button>
    </section>
    {data && data.summary.total === 0 && !hasFilters ? <section className="notifications-empty-showcase" aria-labelledby="notifications-empty-title">
      <img src={emptyNotifications} alt="" />
      <span>You’re all caught up!</span>
      <h2 id="notifications-empty-title">No notifications yet</h2>
      <p>Plan decisions, workflow outcomes and publication updates will appear here when DevPilot records them.</p>
      <div><button onClick={() => void load(true)} disabled={loading}><RefreshCw className={loading ? "is-spinning" : ""} size={15} />Refresh</button><button className="is-secondary" onClick={() => navigate("/dashboard")}>Return to Dashboard</button></div>
    </section> : <div className="notifications-layout">
      <section id="notification-feed-panel" className={`notifications-feed${loading && data ? " is-refreshing" : ""}`} role="tabpanel" tabIndex={0} aria-labelledby={`notification-tab-${activeTab}`} aria-busy={loading}>
        <header><div><h2 id="notification-feed-title">Activity feed</h2><p>{effectiveUnreadOnly ? "Unread saved events" : "Newest saved events first"}</p></div><button aria-label="Refresh notifications" disabled={loading} onClick={() => void load(true)}><RefreshCw className={loading ? "is-spinning" : ""} size={15} /> Refresh</button></header>
        {loading && !data ? <div className="notifications-skeleton" aria-label="Loading notifications" aria-busy="true">{[1, 2, 3, 4].map((item) => <span key={item} aria-hidden="true"><i /><b /><em /></span>)}</div> : data?.notifications.length ? <ul className="notification-feed-list">{data.notifications.map((item) => {
          const destination = safeNotificationDestination(item.resource_url); const tone = notificationTone(item.kind); const categoryName = notificationCategory(item.kind);
          return <li key={item.id} className={`${item.is_read ? "" : "is-unread"}${openingId === item.id ? " is-pending" : ""}`} data-tone={tone}><button type="button" disabled={openingId === item.id} aria-busy={openingId === item.id} onClick={() => void open(item)} aria-label={`${item.is_read ? "Open" : "Mark as read and open"} ${item.title}`}>
            <NotificationIcon item={item} /><span className="notification-feed__copy"><span><strong>{item.title}</strong>{!item.is_read && <i>New</i>}</span><p>{item.message}</p><small><time title={new Date(item.created_at).toLocaleString()}>{relativeNotificationTime(item.created_at)}</time><span>{categoryName === "other" ? "System" : categoryName}</span></small></span>
            <span className={`notification-feed__outcome is-${tone}`}>{notificationOutcome(item.kind)}</span>{openingId === item.id ? <RefreshCw className="notification-feed__chevron is-spinning" size={17} aria-label="Updating notification" /> : destination ? <ChevronRight className="notification-feed__chevron" size={17} /> : <span className="notification-feed__read"><Check size={14} />{item.is_read ? "Read" : "Mark read"}</span>}
          </button></li>;
        })}</ul> : <div className="notifications-empty"><img src={emptyNotifications} alt="" /><h2>{data?.summary.total ? "No matching notifications" : "You’re all caught up"}</h2><p>{data?.summary.total ? "Adjust the category, unread, or date filters to see other saved events." : "Plan decisions and workflow outcomes will appear here when DevPilot records them."}</p>{hasFilters ? <button onClick={resetFilters}><RotateCcw size={15} /> Reset filters</button> : <button onClick={() => void load()}><RefreshCw size={15} /> Refresh</button>}</div>}
        {!!data?.pagination.total_pages && data.pagination.total_pages > 1 && <footer className="notifications-pagination"><span>Page {data.pagination.page} of {data.pagination.total_pages}</span><div><button disabled={!data.pagination.has_previous || loading} onClick={() => setPage((value) => Math.max(1, value - 1))}><ChevronLeft size={15} /> Previous</button><button disabled={!data.pagination.has_next || loading} onClick={() => setPage((value) => value + 1)}>Next <ChevronRight size={15} /></button></div></footer>}
      </section>
      <aside className="notifications-filter-panel" aria-labelledby="notification-filter-title">
        <header><span><SlidersHorizontal size={17} /></span><div><h2 id="notification-filter-title">Filter notifications</h2><p>Apply filters to saved records.</p></div></header>
        <div className="notifications-filter-panel__body">
          <label className="notifications-switch"><span><strong>Unread only</strong><small>Hide notifications you have reviewed.</small></span><input type="checkbox" checked={unreadOnly} disabled={activeTab === "unread"} onChange={(event) => { setUnreadOnly(event.target.checked); setPage(1); }} /><i aria-hidden="true" /></label>
          <label><span>Category</span><select value={category ?? "all"} onChange={(event) => setTab(event.target.value as NotificationCategory)}><option value="all">All categories</option><option value="workflow">Workflow</option><option value="plan">Plan</option><option value="publication">Publication</option></select></label>
          <label><span>Date recorded</span><select value={dateRange} onChange={(event) => { setDateRange(event.target.value as DateRange); setPage(1); }}><option value="all">Any time</option><option value="7">Last 7 days</option><option value="30">Last 30 days</option></select></label>
          <button className="notifications-reset" disabled={!hasFilters} onClick={resetFilters}><RotateCcw size={14} /> Reset filters</button>
        </div>
        <div className="notifications-filter-panel__note"><Inbox size={17} /><p><strong>Real records only</strong><span>Counts and filters come from notifications saved for your account.</span></p></div>
      </aside>
    </div>}
  </main>;
}
