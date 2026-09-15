import { AlertCircle, Clock3, Globe2, LockKeyhole } from "lucide-react";
import { FaGithub } from "react-icons/fa";

interface RepositoryCardProps {
  name: string;
  description: string;
  issues: number;
  analyzed: string;
  visibility: "Private" | "Public";
  onView?: () => void;
}

export function RepositoryCard({ name, description, issues, analyzed, visibility, onView }: RepositoryCardProps) {
  return (
    <article className="dashboard-repository-card">
      <div className="dashboard-repository-card__top">
        <span className="dashboard-github-icon">
            <FaGithub
              size={27}
              aria-hidden="true"
            />
        </span>
        <div>
          <h3>{name}</h3>
          <p>{description}</p>
        </div>
        <span className={`dashboard-visibility dashboard-visibility--${visibility.toLowerCase()}`}>
          {visibility === "Private" ? <LockKeyhole size={13} /> : <Globe2 size={13} />}
          {visibility}
        </span>
      </div>
      <div className="dashboard-repository-card__bottom">
        <span><AlertCircle size={14} /> {issues} Open Issues</span>
        <span><Clock3 size={14} /> Last analyzed: {analyzed}</span>
        <button type="button" className="dashboard-view-button" onClick={onView}>View</button>
      </div>
    </article>
  );
}
