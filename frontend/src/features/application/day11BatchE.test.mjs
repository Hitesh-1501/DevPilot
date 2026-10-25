import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { URL } from "node:url";

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");
const notifications = read("./pages/NotificationsPage.tsx");
const settings = read("./pages/SettingsPage.tsx");
const applicationCss = read("./styles/application.css");
const sidebar = read("../../components/AppSidebar.tsx");
const header = read("../../components/AppHeader.tsx");
const layout = read("../../layouts/AppLayout.tsx");
const shellCss = read("../dashboard/styles/dashboard-shell.css");

test("notifications preserve stale records, separate empty states, and guard mutations", () => {
  assert.match(notifications, /loading && !data \? <div className="notifications-skeleton"/);
  assert.match(notifications, /Previously loaded notifications remain available below/);
  assert.match(notifications, /summary\.total === 0 && !hasFilters/);
  assert.match(notifications, /No matching notifications/);
  assert.match(notifications, /if \(openingId\) return/);
  assert.match(notifications, /if \(markingAll \|\| !data\?\.summary\.unread\) return/);
  assert.match(notifications, /await markNotificationRead\(item\.id\);[\s\S]*setData/);
  assert.match(notifications, /await markAllNotificationsRead\(\);[\s\S]*setActionNotice/);
});

test("notification tabs provide roving keyboard focus and exact-item pending feedback", () => {
  assert.match(notifications, /rovingIndexForKey\(current, event\.key, tabs\.length\)/);
  assert.match(notifications, /tabIndex=\{activeTab === tab\.value \? 0 : -1\}/);
  assert.match(notifications, /aria-controls="notification-feed-panel"/);
  assert.match(notifications, /aria-busy=\{openingId === item\.id\}/);
  assert.match(notifications, /application-action-toast/);
});

test("settings preserve truthful provider and repository states while refreshing", () => {
  assert.match(settings, /loading && !data \? <SettingsSkeleton/);
  assert.match(settings, /settings-loaded\$\{loading \? " is-refreshing"/);
  assert.match(settings, /Previously loaded settings remain available below/);
  assert.match(settings, /Configured provider for DevPilot AI workflows/);
  assert.match(settings, /Additional provider integration is not available yet/);
  assert.match(settings, /Managed per repository/);
  assert.match(settings, /rovingIndexForKey\(current, event\.key, 2\)/);
});

test("shared navigation preserves active-route semantics and account-menu focus ownership", () => {
  assert.match(sidebar, /aria-current=\{current === to \? "page" : undefined\}/);
  assert.match(header, /ref=\{menuTriggerRef\}[\s\S]*app-header__profile-trigger/);
  assert.doesNotMatch(header, /ref=\{menuTriggerRef\}[\s\S]{0,120}app-header__primary-action/);
  assert.match(header, /event\.key === "Escape"/);
  assert.match(header, /rovingIndexForKey\(current, event\.key, items\.length\)/);
});

test("mobile drawer traps focus, restores it, and locks body scrolling", () => {
  assert.match(layout, /trapTabKey\(event, navigation\)/);
  assert.match(layout, /navigationOpenerRef\.current\.focus\(\)/);
  assert.match(layout, /document\.body\.style\.overflow = "hidden"/);
  assert.match(layout, /document\.body\.style\.overflow = previousOverflow/);
  assert.match(layout, /event\.key === "Escape"/);
});

test("Batch E motion is subtle and fully disabled for reduced motion", () => {
  assert.match(applicationCss, /application-row-in/);
  assert.match(applicationCss, /application-action-toast/);
  assert.match(applicationCss, /prefers-reduced-motion:reduce/);
  assert.match(applicationCss, /notification-feed-list li[\s\S]*animation:none!important/);
  assert.match(shellCss, /app-account-menu-in/);
  assert.match(shellCss, /app-scrim-in/);
  assert.match(shellCss, /prefers-reduced-motion: reduce/);
  assert.match(shellCss, /app-header__profile-menu,.app-shell__scrim\{animation:none\}/);
});

