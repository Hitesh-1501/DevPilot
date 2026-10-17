import assert from "node:assert/strict";
import test from "node:test";
import { URLSearchParams } from "node:url";

import {
  isCurrentApprovedPlan,
  isWorkflowLaunchRequested,
  selectWorkflowPlan,
  workflowLaunchSearch,
} from "./workflowBinding.ts";

const plan = (id, approval_status = "approved") => ({
  id,
  status: "completed",
  approval_status,
  tasks: [{ id: `${id}-task` }],
});

test("an exact selected latest approved plan is eligible for workflow start", () => {
  const v2 = plan("plan-v2");
  const v1 = plan("plan-v1");
  const selection = selectWorkflowPlan([v2, v1], v2.id);
  assert.equal(selection.plan, v2);
  assert.equal(selection.latestPlanId, v2.id);
  assert.equal(isCurrentApprovedPlan(selection), true);
});

test("historical and unapproved plan versions cannot authorize a new workflow", () => {
  const v2 = plan("plan-v2", "awaiting_approval");
  const v1 = plan("plan-v1");
  assert.equal(isCurrentApprovedPlan(selectWorkflowPlan([v2, v1], v1.id)), false);
  assert.equal(isCurrentApprovedPlan(selectWorkflowPlan([v2, v1], v2.id)), false);
  assert.equal(selectWorkflowPlan([v2, v1], "missing").plan, null);
});

test("approved-plan navigation preserves exact plan identity and requests a new run", () => {
  const query = workflowLaunchSearch("plan-v2");
  const params = new URLSearchParams(query);
  assert.equal(params.get("plan"), "plan-v2");
  assert.equal(params.get("start"), "1");
  assert.equal(isWorkflowLaunchRequested(params), true);
  assert.equal(isWorkflowLaunchRequested(new URLSearchParams("runId=old-v1")), false);
});
