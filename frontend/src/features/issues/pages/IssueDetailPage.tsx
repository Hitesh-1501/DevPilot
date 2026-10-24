import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { CalendarDays, ChevronRight, CircleDot, ExternalLink, FileText, MessageSquare, Pencil, Sparkles, Tag, UserRound } from "lucide-react";

import { getApiErrorMessage } from "../../../api/errorMessage";
import { getRepository, type GitHubRepository } from "../../onboarding/api/githubApi";
import { getAllIssueComments, getIssue, type Issue, type IssueComment } from "../api/issuesApi";
import { PriorityBadge, StatusBadge, LabelChip } from "../components/Badge";
import { ErrorState, LoadingState } from "../components/AsyncState";
import { IssueMarkdown } from "../components/IssueMarkdown";
import { derivePriorityFromLabels } from "../utils/priority";
import { formatDate, formatTimeAgo } from "../utils/formatTime";
import "../styles/issues-shared.css";
import "../styles/issue-detail.css";

export default function IssueDetailPage() {
  const { repositoryId = "", issueNumber = "" } = useParams();
  const navigate = useNavigate();

  const [issue, setIssue] = useState<Issue | null>(null);
  const [repository, setRepository] = useState<GitHubRepository | null>(null);
  const [comments, setComments] = useState<IssueComment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [commentsLoading, setCommentsLoading] = useState(true);
  const [commentsError, setCommentsError] = useState<string | null>(null);

  const loadComments = useCallback(() => {
    setCommentsLoading(true);
    setCommentsError(null);
    getAllIssueComments(repositoryId, Number(issueNumber))
      .then(setComments)
      .catch((loadError) => setCommentsError(getApiErrorMessage(loadError, "Unable to load comments.")))
      .finally(() => setCommentsLoading(false));
  }, [repositoryId, issueNumber]);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);

    Promise.all([
      getIssue(repositoryId, Number(issueNumber)),
      getRepository(repositoryId),
    ])
      .then(([issueResult, repositoryResult]) => {
        setIssue(issueResult);
        setRepository(repositoryResult);
        loadComments();
      })
      .catch((loadError) => setError(getApiErrorMessage(loadError, "Unable to load this issue.")))
      .finally(() => setLoading(false));
  }, [repositoryId, issueNumber, loadComments]);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) return <LoadingState label="Loading issue…" />;
  if (error || !issue) return <ErrorState message={error ?? "Issue not found."} onRetry={load} />;

  const priority = derivePriorityFromLabels(issue.labels);

  return (
    <div className="issue-detail-page">
      <nav className="issue-detail-breadcrumb" aria-label="Breadcrumb">
        <Link to={`/repositories/${repositoryId}/issues`}>Issues</Link>
        <ChevronRight size={14} aria-hidden="true" />
        <span>{repository?.name ?? "Repository"}</span>
        <ChevronRight size={14} aria-hidden="true" />
        <span>#{issue.number}</span>
      </nav>

      <div className="issue-detail-header">
        <div>
          <h1>
            <span className="issue-detail-header__number">#{issue.number}</span>
            {issue.title}
          </h1>
          <div className="issue-detail-header__badges">
            <StatusBadge state={issue.state} />
            <PriorityBadge priority={priority} />
            {issue.labels.map((label) => (
              <LabelChip key={label} label={label} />
            ))}
          </div>
        </div>

        <div className="issue-detail-header__actions">
          <button
            type="button"
            className="issue-detail-action issue-detail-action--primary"
            onClick={() => navigate(`/issues/${repositoryId}/${issue.number}/analysis`)}
          >
            <Sparkles size={16} aria-hidden="true" />
            Analyze with AI
          </button>
          <a
            className="issue-detail-action"
            href={`${issue.html_url}#issue-editing`}
            target="_blank"
            rel="noreferrer"
          >
            <Pencil size={15} aria-hidden="true" />
            Edit
          </a>
          <a className="issue-detail-action" href={issue.html_url} target="_blank" rel="noreferrer">
            <ExternalLink size={15} aria-hidden="true" />
            Open in GitHub
          </a>
        </div>
      </div>

      <div className="issue-detail-grid">
        <div className="issue-detail-main">
          <section className="issue-detail-card">
            <div className="issue-detail-card__heading"><span><FileText size={20} /></span><h2>Description</h2></div>
            {issue.body?.trim() ? <IssueMarkdown value={issue.body} /> : <p className="issue-detail-empty">No description provided.</p>}
          </section>

          <section className="issue-detail-card">
            <h2>
              <MessageSquare size={16} aria-hidden="true" />
              Discussion {comments.length > 0 && `(${comments.length})`}
            </h2>

            {commentsLoading ? (
              <LoadingState label="Loading comments…" />
            ) : commentsError ? (
              <ErrorState message={commentsError} onRetry={loadComments} />
            ) : comments.length === 0 ? (
              <div className="issue-discussion-empty"><span><MessageSquare size={26} /></span><strong>No comments yet</strong><p>Discussion from GitHub will appear here after synchronization.</p></div>
            ) : (
              <ul className="issue-detail-comments">
                {comments.map((comment) => (
                  <li key={comment.id}>
                    <div className="issue-detail-comments__meta">
                      <strong>{comment.author_login ?? "unknown"}</strong>
                      <span>{formatTimeAgo(comment.created_at)}</span>
                    </div>
                    {comment.body?.trim() ? <IssueMarkdown value={comment.body} /> : <p>No comment text.</p>}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>

        <aside className="issue-detail-sidebar">
          <h2><CircleDot size={17} /> Issue information</h2>
          <dl>
            <div>
              <dt><MessageSquare size={15} /> Repository</dt>
              <dd><Link to={`/repositories/${repositoryId}`}>{repository?.name ?? "—"}</Link></dd>
            </div>
            <div>
              <dt><UserRound size={15} /> Reporter</dt>
              <dd>{issue.author_login ?? "Unknown"}</dd>
            </div>
            <div>
              <dt><UserRound size={15} /> Assignee</dt>
              <dd>{issue.assignee_login ?? "Unassigned"}</dd>
            </div>
            <div>
              <dt><Tag size={15} /> Labels</dt>
              <dd>
                {issue.labels.length > 0 ? (
                  <span className="issue-detail-sidebar__labels">
                    {issue.labels.map((label) => (
                      <LabelChip key={label} label={label} />
                    ))}
                  </span>
                ) : (
                  "—"
                )}
              </dd>
            </div>
            <div>
              <dt>Priority</dt>
              <dd>
                <PriorityBadge priority={priority} />
              </dd>
            </div>
            <div>
              <dt>Status</dt>
              <dd>
                <StatusBadge state={issue.state} />
              </dd>
            </div>
            <div>
              <dt><CalendarDays size={15} /> Created</dt>
              <dd>{formatDate(issue.github_created_at)}</dd>
            </div>
            <div>
              <dt><CalendarDays size={15} /> Updated</dt>
              <dd>{formatDate(issue.github_updated_at)}</dd>
            </div>
          </dl>
        </aside>
      </div>
    </div>
  );
}
