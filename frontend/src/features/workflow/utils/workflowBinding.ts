import type { EngineeringPlan } from "../../issues/api/engineeringPlanApi";

export interface WorkflowPlanSelection {
  plan: EngineeringPlan | null;
  latestPlanId: string | null;
}

export function selectWorkflowPlan(
  plans: EngineeringPlan[],
  requestedPlanId: string | null,
): WorkflowPlanSelection {
  return {
    plan: requestedPlanId
      ? plans.find((plan) => plan.id === requestedPlanId) ?? null
      : plans[0] ?? null,
    latestPlanId: plans[0]?.id ?? null,
  };
}

export function isCurrentApprovedPlan(
  selection: WorkflowPlanSelection | null | undefined,
): boolean {
  const plan = selection?.plan;
  return Boolean(
    plan
      && plan.id === selection?.latestPlanId
      && plan.status === "completed"
      && plan.approval_status === "approved",
  );
}

export function workflowLaunchSearch(planId: string): string {
  const params = new URLSearchParams({ plan: planId, start: "1" });
  return `?${params.toString()}`;
}

export function isWorkflowLaunchRequested(params: URLSearchParams): boolean {
  return params.get("start") === "1"
    || Boolean(params.get("plan") && !params.get("runId"));
}
