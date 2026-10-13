import { ArrowUpRight, GitBranch, Globe2, LockKeyhole } from "lucide-react";
import { FaGithub } from "react-icons/fa";

interface RepositoryCardProps {
  name: string;
  description: string;
  branch?: string;
  language?: string | null;
  visibility: string;
  onView?: () => void;
}

export function RepositoryCard({ name, description, branch, language, visibility, onView }: RepositoryCardProps) {
  return <button type="button" className="dashboard-repository-row" onClick={onView}>
    <span className="dashboard-repository-row__icon"><FaGithub size={20} aria-hidden="true" /></span>
    <span className="dashboard-repository-row__main"><strong>{name}</strong><small>{description}</small></span>
    <span className="dashboard-repository-row__meta"><span>{visibility === "Private" ? <LockKeyhole size={13} /> : <Globe2 size={13} />}{visibility}</span><span><GitBranch size={13} />{branch ?? "Unknown branch"}</span>{language && <span>{language}</span>}</span>
    <ArrowUpRight className="dashboard-repository-row__arrow" size={17} aria-hidden="true" />
  </button>;
}
