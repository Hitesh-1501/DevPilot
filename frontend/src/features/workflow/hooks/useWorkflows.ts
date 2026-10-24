import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef } from "react";
import { listEngineeringPlans } from "../../issues/api/engineeringPlanApi";
import { profileQueryKeys } from "../../application/hooks/useProfileData";
import {
  cancelWorkflow,
  createScopeRevision,
  reviewInspectionFindings,
  executeWorkflowTask,
  executePublication,
  reconcilePublication,
  getPublicationLifecycle,
  getWorkflow,
  listWorkflows,
  preparePublication,
  approvePublication,
  runPostChangeAgents,
  savePublicationDocumentation,
  savePublicationReview,
  startWorkflow,
  type WorkflowRun,
} from "../api/workflowApi";

import { isWorkflowExecuting } from "../utils/workflowWorkspaceState";
import { selectWorkflowPlan } from "../utils/workflowBinding";

const POLL_MS = 2000;

export const workflowKeys = {
  all: ["workflows"] as const,
  issue: (repositoryId: string, issueNumber: number) =>
    ["workflows", "issue", repositoryId, issueNumber] as const,
  plan: (repositoryId: string, issueNumber: number, planId?: string | null) =>
    ["workflows", "plan", repositoryId, issueNumber, planId ?? "latest"] as const,
  mine: ["workflows", "mine"] as const,
  detail: (runId: string) => ["workflows", "detail", runId] as const,
  publication: (runId: string) => ["workflows", "publication", runId] as const,
};

/** Runs for one issue, newest first. Polls while a run is executing. */
export function useIssueWorkflows(repositoryId: string, issueNumber: number) {
  return useQuery({
    queryKey: workflowKeys.issue(repositoryId, issueNumber),
    queryFn: () => listWorkflows(repositoryId, issueNumber),
    refetchInterval: (query) => {
      const latest = query.state.data?.[0];
      return latest && isWorkflowExecuting(latest)
        ? POLL_MS
        : false;
    },
  });
}

export function usePublicationLifecycle(runId: string | null, enabled: boolean) {
  return useQuery({
    queryKey: workflowKeys.publication(runId ?? "none"),
    queryFn: () => getPublicationLifecycle(runId as string),
    enabled: Boolean(runId) && enabled,
  });
}

export function usePublicationActions(runId: string) {
  const queryClient = useQueryClient();
  const update = (data: Awaited<ReturnType<typeof getPublicationLifecycle>>) => {
    queryClient.setQueryData(workflowKeys.publication(runId), data);
    void queryClient.invalidateQueries({ queryKey: profileQueryKeys.dashboardRoot });
  };
  return {
    review: useMutation({ mutationFn: (input: Parameters<typeof savePublicationReview>[1]) => savePublicationReview(runId, input), onSuccess: update }),
    documentation: useMutation({ mutationFn: (input: Parameters<typeof savePublicationDocumentation>[1]) => savePublicationDocumentation(runId, input), onSuccess: update }),
    prepare: useMutation({ mutationFn: (message: string) => preparePublication(runId, message), onSuccess: update }),
    approve: useMutation({ mutationFn: (input: { digest: string; acknowledge: boolean }) => approvePublication(runId, input.digest, input.acknowledge), onSuccess: update }),
    publish: useMutation({ mutationFn: (digest: string) => executePublication(runId, digest), onSuccess: update }),
    reconcile: useMutation({ mutationFn: (digest: string) => reconcilePublication(runId, digest), onSuccess: update }),
  };
}

/** The explicitly requested saved plan plus the latest plan identity for gating. */
export function useWorkflowPlan(repositoryId: string, issueNumber: number, planId: string | null) {
  return useQuery({
    queryKey: workflowKeys.plan(repositoryId, issueNumber, planId),
    queryFn: async () => selectWorkflowPlan(
      await listEngineeringPlans(repositoryId, issueNumber),
      planId,
    ),
  });
}

export function useMyWorkflows() {
  return useQuery({
    queryKey: workflowKeys.mine,
    queryFn: () => listWorkflows(),
  });
}

export function useWorkflowById(runId: string | null) {
  return useQuery({
    queryKey: workflowKeys.detail(runId ?? "none"),
    queryFn: () => getWorkflow(runId as string),
    enabled: Boolean(runId),
    refetchInterval: (query) => {
      const run = query.state.data;
      return run && isWorkflowExecuting(run)
        ? POLL_MS
        : false;
    },
  });
}

export function useStartWorkflow(repositoryId: string, issueNumber: number) {
  const queryClient = useQueryClient();
  const requestIds = useRef(new Map<string, string>());
  const requestKey = (planId?: string) => `devpilot:workflow-start:${repositoryId}:${issueNumber}:${planId ?? "latest"}`;

  return useMutation({
    mutationFn: (planId?: string) => {
      const key = requestKey(planId);
      let id = requestIds.current.get(key);
      try { id ??= sessionStorage.getItem(key) ?? undefined; } catch { /* Storage may be disabled. */ }
      id ??= crypto.randomUUID();
      requestIds.current.set(key, id);
      try { sessionStorage.setItem(key, id); } catch { /* Keep in-memory deduplication. */ }
      return startWorkflow(repositoryId, issueNumber, planId, id);
    },
    onSuccess: (run: WorkflowRun, planId) => {
      const key = requestKey(planId);
      requestIds.current.delete(key);
      try { sessionStorage.removeItem(key); } catch { /* Storage may be disabled. */ }
      queryClient.setQueryData<WorkflowRun[]>(
        workflowKeys.issue(repositoryId, issueNumber),
        (runs = []) => [run, ...runs.filter((existing) => existing.id !== run.id)],
      );
      queryClient.setQueryData(workflowKeys.detail(run.id), run);
      void queryClient.invalidateQueries({ queryKey: workflowKeys.mine });
      void queryClient.invalidateQueries({ queryKey: profileQueryKeys.dashboardRoot });
    },
  });
}

export function useCancelWorkflow(repositoryId: string, issueNumber: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (runId: string) => cancelWorkflow(runId),
    onSuccess: (run: WorkflowRun) => {
      queryClient.setQueryData<WorkflowRun[]>(
        workflowKeys.issue(repositoryId, issueNumber),
        (runs = []) => runs.map((existing) => (existing.id === run.id ? run : existing)),
      );
      queryClient.setQueryData(workflowKeys.detail(run.id), run);
      void queryClient.invalidateQueries({ queryKey: workflowKeys.mine });
      void queryClient.invalidateQueries({ queryKey: profileQueryKeys.dashboardRoot });
    },
  });
}

export function useExecuteWorkflowTask(repositoryId: string, issueNumber: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ runId, taskId, review }: { runId: string; taskId: string; review?: boolean }) =>
      review ? reviewInspectionFindings(runId, taskId) : executeWorkflowTask(runId, taskId),
    onSuccess: (run) => {
      queryClient.setQueryData<WorkflowRun[]>(
        workflowKeys.issue(repositoryId, issueNumber),
        (runs = []) => runs.map((item) => (item.id === run.id ? run : item)),
      );
      queryClient.setQueryData(workflowKeys.detail(run.id), run);
      void queryClient.invalidateQueries({
        queryKey: workflowKeys.issue(repositoryId, issueNumber),
      });
      void queryClient.invalidateQueries({ queryKey: workflowKeys.mine });
      void queryClient.invalidateQueries({ queryKey: profileQueryKeys.dashboardRoot });
    },
    onSettled: (_data, _error, variables) => {
      // An HTTP error can follow a committed failure state. Always re-read the run.
      void queryClient.invalidateQueries({ queryKey: workflowKeys.detail(variables.runId) });
      void queryClient.invalidateQueries({ queryKey: workflowKeys.issue(repositoryId, issueNumber) });
    },
  });
}

export function useScopeRevision(repositoryId: string, issueNumber: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ runId, selections }: { runId: string; selections?: Record<string, string> }) =>
      createScopeRevision(runId, selections),
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: ["workflows", "plan", repositoryId, issueNumber],
      });
    },
  });
}

export function usePostChangeAgents(repositoryId: string, issueNumber: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ runId, executeTests }: { runId: string; executeTests: boolean }) => runPostChangeAgents(runId, executeTests),
    onSuccess: (run) => {
      queryClient.setQueryData<WorkflowRun[]>(
        workflowKeys.issue(repositoryId, issueNumber),
        (runs = []) => runs.map((item) => (item.id === run.id ? run : item)),
      );
      queryClient.setQueryData(workflowKeys.detail(run.id), run);
      void queryClient.invalidateQueries({ queryKey: workflowKeys.mine });
      void queryClient.invalidateQueries({ queryKey: profileQueryKeys.dashboardRoot });
    },
  });
}
