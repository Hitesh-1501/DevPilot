import { authenticatedClient } from "../../auth/api/authenticatedClient";

export interface KnowledgeProvenance {
  kind?: string;
  id?: string;
  branch?: string | null;
  revision?: string | null;
  [key: string]: unknown;
}

export interface KnowledgeLesson {
  title?: string;
  summary?: string;
  text?: string;
  [key: string]: unknown;
}

export interface KnowledgeItem {
  id: string;
  workflow_id: string;
  repository_id: string;
  issue_id: string | null;
  schema_version: number;
  evidence_digest: string;
  title: string;
  summary: string;
  issue_context: Record<string, unknown>;
  solution_summary: string | null;
  lessons_learned: KnowledgeLesson[];
  provenance: KnowledgeProvenance[];
  keywords: string[];
  source_revision: string | null;
  trust_label: string;
  created_at: string;
}

export interface KnowledgeSearchResponse {
  items: KnowledgeItem[];
  limit: number;
  scope: string;
  trust_notice: string;
}

export interface SimilarSolutionCandidate {
  knowledge_id: string;
  issue_id: string;
  issue_number: number | null;
  issue_title: string;
  solution_summary: string;
  lessons_learned: KnowledgeLesson[];
  score: number;
  semantic_score: number;
  score_breakdown: Record<string, number>;
  score_explanations: string[];
  source_alignment: string;
  source_branch: string | null;
  source_revision: string | null;
  evidence_digest: string;
  provenance: KnowledgeProvenance[];
  trust_label: string;
}

export interface SimilarSolutionListResponse {
  issue_id: string;
  repository_id: string;
  candidates: SimilarSolutionCandidate[];
  limit: number;
  minimum_semantic_score: number;
  trust_notice: string;
}

export interface ReusableKnowledgeContextResponse {
  issue_id: string;
  repository_id: string;
  selected: SimilarSolutionCandidate[];
  reusable_knowledge: Array<Record<string, unknown>>;
  context_characters: number;
  trust_notice: string;
}

export const searchKnowledge = async (
  repositoryId: string,
  query: string,
  limit = 10,
  signal?: AbortSignal,
): Promise<KnowledgeSearchResponse> => {
  const { data } = await authenticatedClient.get<KnowledgeSearchResponse>("/knowledge", {
    params: { repository_id: repositoryId, query: query.trim(), limit },
    signal,
    timeout: 12000,
  });
  return data;
};

export const findSimilarSolutions = async (
  repositoryId: string,
  issueNumber: number,
  limit = 5,
): Promise<SimilarSolutionListResponse> => {
  const { data } = await authenticatedClient.get<SimilarSolutionListResponse>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}/similar-solutions`,
    { params: { limit }, timeout: 15000 },
  );
  return data;
};

export const selectReusableKnowledge = async (
  repositoryId: string,
  issueNumber: number,
  knowledgeIds: string[],
): Promise<ReusableKnowledgeContextResponse> => {
  const { data } = await authenticatedClient.post<ReusableKnowledgeContextResponse>(
    `/github/repositories/${repositoryId}/issues/${issueNumber}/reusable-context`,
    { knowledge_ids: knowledgeIds },
    { timeout: 15000 },
  );
  return data;
};
