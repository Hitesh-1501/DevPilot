import { BookOpen, ExternalLink } from "lucide-react";
import { Link } from "react-router-dom";

import type { GitHubRepository } from "../../onboarding/api/githubApi";

interface RepositoryChromeProps {
  repository: GitHubRepository;
  repositoryId: string;
  activeTab: "overview" | "branches" | "issues" | "settings";
}

export function RepositoryChrome({ repository, repositoryId, activeTab }: RepositoryChromeProps) {
  const name = repository.full_name ?? `${repository.owner}/${repository.name}`;

  return (
    <>
      <nav className="repository-breadcrumb" aria-label="Breadcrumb">
        <Link to="/repositories">Repositories</Link>
        <span>/</span>
        <span>{repository.name}</span>
      </nav>

      <header className="repository-detail-header">
        <div className="repository-identity">
          <span className="repository-identity__icon"><BookOpen size={25} aria-hidden="true" /></span>
          <div>
            <div className="repository-identity__title">
              <h1>{name}</h1>
              <span className="repository-visibility"><i aria-hidden="true" />{repository.visibility}</span>
            </div>
            <p>{repository.description?.trim() || "No repository description."}</p>
          </div>
        </div>
        {repository.html_url && (
          <a href={repository.html_url} target="_blank" rel="noreferrer">
            Open in GitHub <ExternalLink size={15} aria-hidden="true" />
          </a>
        )}
      </header>

      <nav className="repository-tabs" aria-label="Repository sections">
        <Link className={activeTab === "overview" ? "is-active" : ""} to={`/repositories/${repositoryId}`}>Overview</Link>
        <Link className={activeTab === "branches" ? "is-active" : ""} to={`/repositories/${repositoryId}/branches`}>Branches</Link>
        <Link className={activeTab === "issues" ? "is-active" : ""} to={`/repositories/${repositoryId}/issues`}>Issues</Link>
        <Link className={activeTab === "settings" ? "is-active" : ""} to={`/repositories/${repositoryId}/settings`}>Settings</Link>
      </nav>
    </>
  );
}
