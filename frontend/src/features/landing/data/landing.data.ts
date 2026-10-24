import type { LucideIcon } from "lucide-react";
import type { IconType } from "react-icons";
import { FaGithub } from "react-icons/fa";
import {
  Bot,
  ClipboardList,
  Code2,
  FileCode2,
  FileSearch,
  FlaskConical,
  FolderSearch,
  GitBranch,
  Search,
  ShieldCheck,
} from "lucide-react";

export interface FeatureItem {
  title: string;
  description: string;
  icon: LucideIcon | IconType;
  iconClassName: string;
}

export interface WorkflowItem {
  step: number;
  title: string;
  description: string;
  icon: LucideIcon | IconType;
  iconClassName: string;
}

export interface AgentItem {
  title: string;
  description: string;
  icon: LucideIcon | IconType;
  iconClassName: string;
}

export const navItems = [
  { label: "Home", href: "#home" },
  { label: "Features", href: "#features" },
  { label: "How It Works", href: "#how-it-works" },
  { label: "About", href: "#about" },
];

export const features: FeatureItem[] = [
  {
    title: "GitHub Integration",
    description: "Connect authorized repositories and synchronize issues and branches.",
    icon: FaGithub,
    iconClassName: "landing-icon--github",
  },
  {
    title: "AI Issue Analysis",
    description: "Turn issue context into structured findings, evidence, and uncertainty.",
    icon: Search,
    iconClassName: "landing-icon--issue",
  },
  {
    title: "Engineering Planning",
    description: "Prepare ordered implementation tasks, dependencies, tests, and rollback guidance.",
    icon: ClipboardList,
    iconClassName: "landing-icon--planning",
  },
  {
    title: "Code Review & Testing",
    description: "Review proposed changes and record applicable isolated validation results.",
    icon: ShieldCheck,
    iconClassName: "landing-icon--testing",
  },
];

export const workflow: WorkflowItem[] = [
  {
    step: 1,
    title: "Select GitHub Issue",
    description: "Choose a synchronized issue from an authorized repository.",
    icon: FaGithub,
    iconClassName: "landing-icon--github",
  },
  {
    step: 2,
    title: "AI Analysis",
    description: "Review structured findings, evidence, and uncertainty.",
    icon: Search,
    iconClassName: "landing-icon--issue",
  },
  {
    step: 3,
    title: "Engineering Plan",
    description: "Generate ordered tasks, dependencies, tests, and rollback guidance.",
    icon: ClipboardList,
    iconClassName: "landing-icon--planning",
  },
  {
    step: 4,
    title: "AI Development",
    description: "Agents prepare scoped code changes within approved file boundaries.",
    icon: Code2,
    iconClassName: "landing-icon--coding",
  },
  {
    step: 5,
    title: "Review & Report",
    description: "Review evidence and approve separately before any publication.",
    icon: FileCode2,
    iconClassName: "landing-icon--report",
  },
];

export const agents: AgentItem[] = [
  {
    title: "Coordinator Agent",
    description: "Coordinates persisted tasks, dependencies, authorization, and agent transitions.",
    icon: Bot,
    iconClassName: "landing-icon--coordinator",
  },
  {
    title: "Issue Analyzer",
    description: "Structures issue findings while separating evidence from AI inference.",
    icon: FileSearch,
    iconClassName: "landing-icon--issue",
  },
  {
    title: "Repository Analyzer",
    description: "Builds bounded context from verified repository files and metadata.",
    icon: FolderSearch,
    iconClassName: "landing-icon--repository",
  },
  {
    title: "Coding Agent",
    description: "Prepares authorized code-change proposals against pinned repository context.",
    icon: Code2,
    iconClassName: "landing-icon--coding",
  },
  {
    title: "Testing Agent",
    description: "Runs applicable allowlisted checks in isolation and records when tests are not run.",
    icon: FlaskConical,
    iconClassName: "landing-icon--testing",
  },
];

export const githubBenefits = [
  "Verified repository context",
  "Issue and pull request access",
  "Backend-owned OAuth state handoff",
];

export const technologyStack = [
  { label: "React", icon: Code2, className: "stack-react" },
  { label: "FastAPI", icon: FlaskConical, className: "stack-fastapi" },
  { label: "LangGraph", icon: GitBranch, className: "stack-langgraph" },
  { label: "GitHub", icon: FaGithub, className: "stack-github" },
];
