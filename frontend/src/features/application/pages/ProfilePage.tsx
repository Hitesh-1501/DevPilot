import { useEffect, useMemo, useState, type ReactNode } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Activity, AtSign, BarChart3, CalendarDays, CheckCircle2, ChevronRight, CircleAlert, Clock3, ExternalLink, FolderGit2, GitCommitHorizontal, Info, Mail, RefreshCw, Settings, ShieldCheck, Star, UserRound, Waypoints, XCircle, type LucideIcon } from "lucide-react";
import { FaGithub as Github } from "react-icons/fa";
import { getApiErrorMessage } from "../../../api/errorMessage";
import { useProfileStore } from "../../auth/store/profileStore";
import { getProfileAnalytics, type Notification, type ProfileAnalyticsData } from "../api/applicationApi";
import { PremiumMetricCard } from "../components/PremiumMetricCard";
import { profileQueryKeys, useProfileSupportingData } from "../hooks/useProfileData";
import { notificationTone, relativeNotificationTime } from "../utils/notificationPresentation";
import { activityChartScale, contributionLevel, contributionMonthLabels, filterActivityBuckets, filterContributionWeeks, githubProfileUrl, profileActivityDestination, profileActivitySeries, profileIdentity, profileInitials, profileMetrics, sortProfileActivity, topLanguageShares } from "../utils/profilePresentation";
import "../styles/application.css";

const activityIcons: Record<string, LucideIcon> = { success: CheckCircle2, failure: XCircle, warning: CircleAlert, info: Activity };
const languageColors = ["#3b82f6", "#facc15", "#8b5cf6", "#22d3ee", "#94a3b8"];

function formatProfileDate(value: string | null | undefined, withTime = false) {
  if (!value) return "Not available";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Not available";
  return withTime ? date.toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : date.toLocaleDateString([], { dateStyle: "medium" });
}

function ProfileSkeleton() {
  return <div className="profile-skeleton" aria-label="Loading profile"><span className="profile-skeleton__hero"><i /><b /><em /><em /></span><div className="profile-skeleton__metrics">{[1, 2, 3, 4].map((item) => <span key={item}><i /><b /><em /></span>)}</div><div className="profile-skeleton__panels"><span /><span /></div></div>;
}

function ProfilePanel({ icon: Icon, title, subtitle, children, className = "", action }: { icon: LucideIcon; title: string; subtitle?: string; children: ReactNode; className?: string; action?: ReactNode }) {
  return <section className={`profile-panel ${className}`.trim()}><header><span><Icon size={18} /></span><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action && <div className="profile-panel__action">{action}</div>}</header>{children}</section>;
}

function SectionUnavailable({ message }: { message: string }) {
  return <div className="profile-section-unavailable"><CircleAlert size={22} /><strong>Data unavailable</strong><p>{message}</p></div>;
}

function ProfileChartSkeleton({ kind }: { kind: "heatmap" | "bars" }) {
  return <div className={`profile-chart-skeleton is-${kind}`} aria-label="Loading chart data"><span /><span /><span /><span /><span /><span /></div>;
}

function ContributionHeatmap({ data, months }: { data: ProfileAnalyticsData["contributions"]; months: number }) {
  if (data.metadata.status === "unavailable" || !data.weeks.length) return <SectionUnavailable message={data.metadata.message || "GitHub did not provide a contribution calendar."} />;
  const weeks = filterContributionWeeks(data.weeks, months);
  const labels = contributionMonthLabels(weeks);
  const total = weeks.reduce((sum, week) => sum + week.days.reduce((daySum, day) => daySum + day.count, 0), 0);
  return <div className="profile-heatmap"><div className="profile-heatmap__scroll" tabIndex={0} aria-label="GitHub contribution calendar, horizontally scrollable"><div className="profile-heatmap__canvas" style={{ width: `${Math.max(420, weeks.length * 14 + 44)}px` }}><div className="profile-heatmap__months">{labels.map((label) => <span key={`${label.index}-${label.label}`} style={{ left: `${44 + label.index * 14}px` }}>{label.label}</span>)}</div><div className="profile-heatmap__body"><div className="profile-heatmap__days"><span>Mon</span><span>Wed</span><span>Fri</span></div><div className="profile-heatmap__grid">{weeks.flatMap((week, weekIndex) => week.days.map((day, dayIndex) => <span key={`${weekIndex}-${day.date}`} className={`is-level-${contributionLevel(day.level, day.count)}`} title={`${day.count} contribution${day.count === 1 ? "" : "s"} on ${formatProfileDate(day.date)}`} aria-label={`${day.count} contributions on ${day.date}`} style={{ gridColumn: weekIndex + 1, gridRow: dayIndex + 1 }} />))}</div></div></div></div><div className="profile-heatmap__footer"><span>{total.toLocaleString()} contributions in the selected period</span><div><small>Less</small>{[0, 1, 2, 3, 4].map((level) => <i key={level} className={`is-level-${level}`} />)}<small>More</small></div></div>{data.metadata.status === "partial" && <p className="profile-section-note"><Info size={12} /> {data.metadata.message}</p>}</div>;
}

function RepositoryActivityChart({ data, days }: { data: ProfileAnalyticsData["activity"]; days: number }) {
  if (data.metadata.status === "unavailable" || !data.buckets.length) return <SectionUnavailable message={data.metadata.message || "GitHub did not provide usable dated activity."} />;
  const buckets = filterActivityBuckets(data.buckets, days);
  const categories = profileActivitySeries;
  const max = activityChartScale(buckets); const width = 660; const height = 178; const left = 34; const right = 8; const plotTop = 12; const plotHeight = 122; const innerWidth = width - left - right; const groupWidth = innerWidth / Math.max(buckets.length, 1); const barWidth = Math.max(3, Math.min(8, (groupWidth - 4) / Math.max(categories.length, 1))); const totals = buckets.reduce((sum, bucket) => sum + bucket.commits + bucket.pull_requests + bucket.issues, 0); const labelEvery = Math.max(1, Math.ceil(buckets.length / 6));
  const commitMetadata = data.commit_metadata || data.metadata;
  const commitUnavailable = commitMetadata.status === "unavailable";
  return <div className="profile-activity-chart"><div className="profile-chart-legend">{categories.map(({ key, label }) => <span key={key} className={`is-${key.replace("_", "-")}${key === "commits" && commitUnavailable ? " is-unavailable" : ""}`} title={key === "commits" ? commitMetadata.message || commitMetadata.scope : undefined}>{label}{key === "commits" && commitUnavailable && <small>Unavailable</small>}</span>)}</div><div className="profile-activity-chart__scroll" tabIndex={0}><svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`Recent observed GitHub activity, ${totals} events or commits represented`}>{[0, .5, 1].map((ratio) => { const value = Math.round(max * (1 - ratio)); const y = plotTop + plotHeight * ratio; return <g key={ratio}><line x1={left} x2={width - right} y1={y} y2={y} /><text className="profile-chart-axis" x={left - 8} y={y + 3} textAnchor="end">{value}</text></g>; })}{totals === 0 && <text className="profile-chart-empty" x={width / 2} y={plotTop + plotHeight / 2} textAnchor="middle">No observed activity in this period</text>}{buckets.map((bucket, index) => { const groupX = left + index * groupWidth; const barsWidth = categories.length * barWidth + Math.max(0, categories.length - 1) * 2; return <g key={bucket.date}><title>{`${formatProfileDate(bucket.date)}: ${bucket.commits} commits, ${bucket.pull_requests} pull requests, ${bucket.issues} issues`}</title>{categories.map(({ key }) => { const value = bucket[key]; const barHeight = value * plotHeight / max; const x = groupX + (groupWidth - barsWidth) / 2 + categories.findIndex((category) => category.key === key) * (barWidth + 2); return <rect key={key} className={`is-${key.replace("_", "-")}`} x={x} y={plotTop + plotHeight - barHeight} width={barWidth} height={barHeight} rx="1.5" />; })}{index % labelEvery === 0 && <text className="profile-chart-date" x={groupX + groupWidth / 2} y="160" textAnchor="middle">{new Date(`${bucket.date}T00:00:00Z`).toLocaleDateString([], { month: "short", day: "numeric", timeZone: "UTC" })}</text>}</g>; })}</svg></div></div>;
}

export default function ProfilePage() {
  const profile = useProfileStore((state) => state.profile); const status = useProfileStore((state) => state.status); const ensureProfile = useProfileStore((state) => state.ensureProfile);
  const queryClient = useQueryClient();
  const support = useProfileSupportingData(profile?.id);
  const dashboard = support.dashboard.data ?? null; const analytics = support.analytics.data ?? null;
  const activity: Notification[] = useMemo(() => sortProfileActivity(support.activity.data?.notifications ?? []), [support.activity.data]);
  const supportLoading = support.dashboard.isPending || support.analytics.isPending || support.activity.isPending;
  const supportError = useMemo(() => {
    const failures = [
      support.dashboard.error ? getApiErrorMessage(support.dashboard.error, "Workflow metrics are unavailable.") : null,
      support.analytics.error ? getApiErrorMessage(support.analytics.error, "GitHub profile analytics are unavailable.") : null,
      support.activity.error ? getApiErrorMessage(support.activity.error, "Recent activity is unavailable.") : null,
    ].filter((value): value is string => Boolean(value));
    return failures.length ? [...new Set(failures)].join(" ") : null;
  }, [support.activity.error, support.analytics.error, support.dashboard.error]);
  const [contributionMonths, setContributionMonths] = useState(12); const [activityDays, setActivityDays] = useState(30);
  const [refreshNotice, setRefreshNotice] = useState<string | null>(null);
  useEffect(() => { if (status === "idle") void ensureProfile(); }, [ensureProfile, status]);
  const refreshAnalytics = useMutation({
    mutationFn: () => getProfileAnalytics(true),
    onSuccess: (data) => {
      if (profile?.id) queryClient.setQueryData(profileQueryKeys.analytics(profile.id), data);
      setRefreshNotice("GitHub analytics refreshed.");
    },
    onError: () => setRefreshNotice(null),
  });
  const retrySupportingData = () => {
    if (refreshAnalytics.isError) {
      refreshAnalytics.mutate();
      return;
    }
    if (support.dashboard.isError) void support.dashboard.refetch();
    if (support.analytics.isError) void support.analytics.refetch();
    if (support.activity.isError) void support.activity.refetch();
  };
  const identity = useMemo(() => profile ? profileIdentity(profile) : null, [profile]); const metrics = useMemo(() => profileMetrics(dashboard, analytics), [analytics, dashboard]); const githubUsername = analytics?.identity.username || profile?.username; const githubUrl = githubProfileUrl(githubUsername); const languages = useMemo(() => topLanguageShares(analytics?.languages.languages || []), [analytics]);
  if (status === "idle" || status === "loading") return <main className="application-page profile-page"><header className="profile-heading"><div className="profile-heading__title"><span><UserRound size={26} /></span><div><h1>Profile</h1><p>Manage your account, view your activity, and track your contributions.</p></div></div></header><ProfileSkeleton /></main>;
  if (!profile || !identity) return <main className="application-page profile-page"><header className="profile-heading"><div className="profile-heading__title"><span><UserRound size={26} /></span><div><h1>Profile</h1><p>Manage your account, view your activity, and track your contributions.</p></div></div></header><div className="profile-unavailable" role="alert"><CircleAlert size={34} /><h2>Profile unavailable</h2><p>Your authenticated profile could not be loaded. Refresh it or sign in again.</p><button onClick={() => void ensureProfile()}><RefreshCw size={15} /> Try again</button></div></main>;
  const displayName = analytics?.identity.name?.trim() || identity.displayName; const avatar = analytics?.identity.avatar_url || profile.avatar_url; const connected = Boolean(analytics && analytics.identity.metadata.status !== "unavailable"); const metricLoading = supportLoading && !dashboard && !analytics;
  return <main className="application-page profile-page">
    <header className="profile-heading"><div className="profile-heading__title"><span><UserRound size={26} /></span><div><h1>Profile</h1><p>Manage your account, view your activity, and track your contributions.</p></div></div><div className="profile-heading__actions"><button type="button" disabled={refreshAnalytics.isPending} onClick={() => { setRefreshNotice(null); refreshAnalytics.mutate(); }} title="Refresh GitHub analytics"><RefreshCw className={refreshAnalytics.isPending ? "is-spinning" : ""} size={15} /> Refresh analytics</button><Link to="/settings"><Settings size={15} /> Account Settings</Link></div></header>
    {refreshNotice && <p className="sr-only" role="status" aria-live="polite">{refreshNotice}</p>}
    {(supportError || refreshAnalytics.isError) && <div className="application-error profile-error" role="alert"><span><CircleAlert size={17} /><span><strong>Some profile data could not be loaded</strong><small>{supportError || getApiErrorMessage(refreshAnalytics.error, "GitHub profile analytics could not be refreshed.")}</small></span></span><button disabled={supportLoading} onClick={retrySupportingData}><RefreshCw className={supportLoading ? "is-spinning" : ""} size={15} /> Retry</button></div>}
    {analytics?.cache.state === "stale" && <div className="profile-cache-note" role="status"><Info size={15} /><span><strong>Saved GitHub analytics</strong>{analytics.cache.message || "The latest refresh failed, so this page is showing the last saved snapshot."}</span></div>}
    <section className="profile-hero"><div className="profile-hero__identity"><div className="profile-hero__avatar">{avatar ? <img src={avatar} alt="" /> : <span>{profileInitials(displayName, profile.username)}</span>}<i aria-hidden="true" /></div><div><h2>{displayName}</h2><p>{identity.handle}</p>{githubUrl && <a href={githubUrl} target="_blank" rel="noreferrer"><Github size={16} /> {githubUsername}<ExternalLink size={13} /></a>}<small><Info size={13} /> GitHub-managed identity is read-only in DevPilot.</small></div></div><dl className="profile-hero__metadata"><div><dt><Mail size={16} /> Email</dt><dd>{identity.email}</dd></div><div><dt><CalendarDays size={16} /> Joined DevPilot</dt><dd>{formatProfileDate(profile.created_at)}</dd></div><div><dt><Clock3 size={16} /> Last login</dt><dd>{formatProfileDate(profile.last_login_at, true)}</dd></div></dl></section>
    <section className="profile-metrics" aria-label="Profile summary"><PremiumMetricCard icon={FolderGit2} label="Total Repositories" value={metricLoading ? "—" : metrics.repositories ?? "Unavailable"} helper={analytics ? "Owned repositories accessible to GitHub" : "Repositories saved in DevPilot"} tone="violet" /><PremiumMetricCard icon={GitCommitHorizontal} label="Total Contributions" value={metricLoading ? "—" : metrics.contributions ?? "Unavailable"} helper="Contributions in the last 12 months" tone="green" /><PremiumMetricCard icon={Waypoints} label="Workflows Executed" value={metricLoading ? "—" : metrics.workflows ?? "Unavailable"} helper="Persisted DevPilot workflow runs" tone="blue" /><PremiumMetricCard icon={Star} label="Total Stars Earned" value={metricLoading ? "—" : metrics.stars ?? "Unavailable"} helper="Across accessible owned repositories" tone="amber" /></section>
    <div className="profile-chart-grid">
      <ProfilePanel icon={Github as unknown as LucideIcon} title="Contribution Activity" subtitle="GitHub contribution history" action={<label className="profile-range-control"><span>Contribution range</span><select value={contributionMonths} onChange={(event) => setContributionMonths(Number(event.target.value))}><option value={3}>Last 3 months</option><option value={6}>Last 6 months</option><option value={12}>Last 12 months</option></select></label>}>{supportLoading && !analytics ? <ProfileChartSkeleton kind="heatmap" /> : analytics ? <ContributionHeatmap data={analytics.contributions} months={contributionMonths} /> : <SectionUnavailable message="GitHub contribution analytics are unavailable." />}</ProfilePanel>
      <ProfilePanel icon={BarChart3} title="Repository Activity" subtitle="Observed public events across owned repositories" action={<label className="profile-range-control"><span>Activity range</span><select value={activityDays} onChange={(event) => setActivityDays(Number(event.target.value))}><option value={7}>Last 7 days</option><option value={30}>Last 30 days</option></select></label>}>{supportLoading && !analytics ? <ProfileChartSkeleton kind="bars" /> : analytics ? <RepositoryActivityChart data={analytics.activity} days={activityDays} /> : <SectionUnavailable message="GitHub repository activity is unavailable." />}</ProfilePanel>
    </div>
    <div className="profile-detail-grid">
      <ProfilePanel icon={UserRound} title="Account Overview" className="profile-account-panel"><dl className="profile-account-rows"><div><dt><UserRound size={15} /> Full name</dt><dd>{displayName}</dd></div><div><dt><AtSign size={15} /> Username</dt><dd>{profile.username}</dd></div><div><dt><Mail size={15} /> Email</dt><dd>{identity.email}</dd></div><div><dt><CalendarDays size={15} /> Member since</dt><dd>{formatProfileDate(profile.created_at)}</dd></div><div><dt><Clock3 size={15} /> Last login</dt><dd>{formatProfileDate(profile.last_login_at, true)}</dd></div><div><dt><ShieldCheck size={15} /> GitHub connection</dt><dd className={connected ? "is-connected" : ""}>{connected ? "Connected" : "Unavailable"}</dd></div></dl><p className="profile-readonly-note"><Info size={14} /> Identity values are managed by GitHub and displayed read-only.</p></ProfilePanel>
      <ProfilePanel icon={Github as unknown as LucideIcon} title="GitHub Identity" className="profile-github-panel" action={githubUrl && <a className="profile-panel-link" href={githubUrl} target="_blank" rel="noreferrer">View on GitHub <ExternalLink size={12} /></a>}><div className="profile-github-identity"><span>{avatar ? <img src={avatar} alt="" /> : <Github size={28} />}</span><div><strong>{githubUsername || "Not available"}</strong><small>{githubUrl || "GitHub profile URL unavailable"}</small></div></div><dl className="profile-github-facts"><div><dt>Public repos</dt><dd>{analytics?.identity.public_repositories ?? "Unavailable"}</dd></div><div><dt>Followers</dt><dd>{analytics?.identity.followers ?? "Unavailable"}</dd></div><div><dt>Following</dt><dd>{analytics?.identity.following ?? "Unavailable"}</dd></div></dl><div className="profile-languages"><strong>Top languages</strong>{languages.length ? <><div className="profile-language-bar">{languages.map((item, index) => <i key={item.name} style={{ width: `${item.percentage}%`, background: languageColors[index] }} title={`${item.name}: ${item.percentage}%`} />)}</div><ul>{languages.map((item, index) => <li key={item.name}><i style={{ background: languageColors[index] }} />{item.name} <span>{item.percentage}%</span></li>)}</ul></> : <p>{analytics?.languages.metadata.message || "Measured language data is unavailable."}</p>}</div></ProfilePanel>
      <ProfilePanel icon={Activity} title="Recent Activity" className="profile-activity-panel" action={<Link className="profile-panel-link" to="/notifications">View all</Link>}>{supportLoading && !activity.length ? <div className="profile-activity-loading"><i /><i /><i /></div> : activity.length ? <ul className="profile-activity-list">{activity.map((item) => { const tone = notificationTone(item.kind); const Icon = activityIcons[tone]; const destination = profileActivityDestination(item.resource_url); const content = <><span className={`is-${tone}`}><Icon size={14} /></span><span><strong>{item.title}</strong><small>{item.message}</small></span><time dateTime={item.created_at} title={formatProfileDate(item.created_at, true)}>{relativeNotificationTime(item.created_at)}</time>{destination && <ChevronRight size={14} />}</>; return <li key={item.id}>{destination ? <Link to={destination}>{content}</Link> : <div>{content}</div>}</li>; })}</ul> : <div className="profile-activity-empty"><Activity size={26} /><strong>No recent activity</strong><p>Saved plan and workflow events will appear here.</p></div>}</ProfilePanel>
    </div>
  </main>;
}
