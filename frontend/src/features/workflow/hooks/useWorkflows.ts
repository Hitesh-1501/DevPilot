import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getLatestEngineeringPlan } from "../../issues/api/engineeringPlanApi";
import {
  cancelWorkflow,
  executeWorkflowTask,
  listWorkflows,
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
};

/** Runs for one issue, newest first. Polls while a run or task is executing. */
export function useIssueWorkflows(repositoryId: string, issueNumber: number) {
  return useQuery({
    queryKey: workflowKeys.issue(repositoryId, issueNumber),
    queryFn: () => listWorkflows(repositoryId, issueNumber),
    refetchInterval: (query) => {
      const latest = query.state.data?.[0];
      if (!latest) return false;
      const isRunning =
        latest.status === "running" ||
        latest.stages.some((s) => s.status === "running") ||
        latest.tasks.some((t) => t.status === "in_progress");
      return isRunning ? POLL_MS : false;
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
    onSuccess: (run: WorkflowRun) => {
      queryClient.setQueryData<WorkflowRun[]>(
        workflowKeys.issue(repositoryId, issueNumber),
        (runs = []) => runs.map((existing) => (existing.id === run.id ? run : existing)),
      );
      void queryClient.invalidateQueries({
        queryKey: workflowKeys.issue(repositoryId, issueNumber),
      });
      void queryClient.invalidateQueries({ queryKey: workflowKeys.mine });
    },
  });
}

