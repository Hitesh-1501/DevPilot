import test from "node:test";
import assert from "node:assert/strict";
import { setTimeout as delay } from "node:timers/promises";
import { QueryClient } from "@tanstack/react-query";
import {
  PROFILE_ANALYTICS_GC_MS,
  PROFILE_ANALYTICS_STALE_MS,
  profileQueryKeys,
} from "./profileCachePolicy.ts";

test("Profile navigation reuses fresh analytics and deduplicates in-flight requests", async () => {
  const client = new QueryClient();
  let calls = 0;
  const queryFn = async () => {
    calls += 1;
    await delay(5);
    return { account: "A" };
  };
  const options = {
    queryKey: profileQueryKeys.analytics("user-a"),
    queryFn,
    staleTime: PROFILE_ANALYTICS_STALE_MS,
    gcTime: PROFILE_ANALYTICS_GC_MS,
  };

  const [first, duplicate] = await Promise.all([
    client.fetchQuery(options), client.fetchQuery(options),
  ]);
  const revisit = await client.fetchQuery(options);

  assert.deepEqual(first, duplicate);
  assert.deepEqual(revisit, first);
  assert.equal(calls, 1);
  client.clear();
});

test("Profile analytics keys isolate accounts and local metric invalidation", async () => {
  const client = new QueryClient();
  client.setQueryData(profileQueryKeys.analytics("user-a"), { account: "A" });
  client.setQueryData(profileQueryKeys.analytics("user-b"), { account: "B" });
  client.setQueryData(profileQueryKeys.dashboard("user-a"), { workflows: 1 });

  await client.invalidateQueries({ queryKey: profileQueryKeys.dashboardRoot });

  assert.equal(client.getQueryState(profileQueryKeys.dashboard("user-a"))?.isInvalidated, true);
  assert.equal(client.getQueryState(profileQueryKeys.analytics("user-a"))?.isInvalidated, false);
  assert.deepEqual(client.getQueryData(profileQueryKeys.analytics("user-b")), { account: "B" });
  client.clear();
});
