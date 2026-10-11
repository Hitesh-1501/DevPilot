import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getLatestEngineeringPlan } from "../../issues/api/engineeringPlanApi";
import {
  cancelWorkflow,
  executeWorkflowTask,
  getWorkflow,
  listWorkflows,
  runPostChangeAgents,
  startWorkflow,
  type WorkflowRun,
} from "../api/workflowApi";

const POLL_MS = 2000;

export const workflowKeys = {
  all: ["workflows"] as const,
  issue: (repositoryId: string, issueNumber: number) =>
    ["workflows", "issue", repositoryId, issueNumber] as const,
  plan: (repositoryId: string, issueNumber: number) =>
    ["workflows", "plan", repositoryId, issueNumber] as const,
  mine: ["workflows", "mine"] as const,
  detail: (runId: string) => ["workflows", "detail", runId] as const,
};

/** Runs for one issue, newest first. Polls while a run is executing. */
export function useIssueWorkflows(repositoryId: string, issueNumber: number) {
  return useQuery({
    queryKey: workflowKeys.issue(repositoryId, issueNumber),
    queryFn: () => listWorkflows(repositoryId, issueNumber),
    refetchInterval: (query) => {
      const latest = query.state.data?.[0];
      return latest?.status === "running" || latest?.tasks.some((task) => task.status === "in_progress")
        ? POLL_MS
        : false;
    },
  });
}

/** The issue's latest engineering plan, or null if none exists yet. */
export function useLatestPlan(repositoryId: string, issueNumber: number) {
  return useQuery({
    queryKey: workflowKeys.plan(repositoryId, issueNumber),
    queryFn: () =>
      getLatestEngineeringPlan(repositoryId, issueNumber).catch(() => null),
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
  });
}

export function useStartWorkflow(repositoryId: string, issueNumber: number) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (planId?: string) =>
      startWorkflow(repositoryId, issueNumber, planId),
    onSuccess: (run: WorkflowRun) => {
      queryClient.setQueryData<WorkflowRun[]>(
        workflowKeys.issue(repositoryId, issueNumber),
        (runs = []) => [run, ...runs.filter((existing) => existing.id !== run.id)],
      );
      void queryClient.invalidateQueries({ queryKey: workflowKeys.mine });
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
      void queryClient.invalidateQueries({ queryKey: workflowKeys.mine });
    },
  });
}

export function useExecuteWorkflowTask(repositoryId: string, issueNumber: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ runId, taskId }: { runId: string; taskId: string }) =>
      executeWorkflowTask(runId, taskId),
    onSuccess: (run) => {
      queryClient.setQueryData<WorkflowRun[]>(
        workflowKeys.issue(repositoryId, issueNumber),
        (runs = []) => runs.map((item) => (item.id === run.id ? run : item)),
      );
      void queryClient.invalidateQueries({ queryKey: workflowKeys.mine });
    },
  });
}

export function usePostChangeAgents(repositoryId: string, issueNumber: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (runId: string) => runPostChangeAgents(runId),
    onSuccess: (run) => {
      queryClient.setQueryData<WorkflowRun[]>(
        workflowKeys.issue(repositoryId, issueNumber),
        (runs = []) => runs.map((item) => (item.id === run.id ? run : item)),
      );
      queryClient.setQueryData(workflowKeys.detail(run.id), run);
      void queryClient.invalidateQueries({ queryKey: workflowKeys.mine });
    },
  });
}
