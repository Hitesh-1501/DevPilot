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
    description: "Connect repositories and access issues, branches, and pull requests.",
    icon: FaGithub,
    iconClassName: "landing-icon--github",
  },
  {
    title: "AI Issue Analysis",
    description: "Understand issues and extract requirements automatically.",
    icon: Search,
    iconClassName: "landing-icon--issue",
  },
  {
    title: "Engineering Planning",
    description: "Generate structured implementation plans and task breakdowns.",
    icon: ClipboardList,
    iconClassName: "landing-icon--planning",
  },
  {
    title: "Code Review & Testing",
    description: "Review changes and generate testing recommendations.",
    icon: ShieldCheck,
    iconClassName: "landing-icon--testing",
  },
];

export const workflow: WorkflowItem[] = [
  {
    step: 1,
    title: "GitHub Issue",
    description: "Select an issue from your repository.",
    icon: FaGithub,
    iconClassName: "landing-icon--github",
  },
  {
    step: 2,
    title: "Issue Analysis",
    description: "AI analyzes the issue and extracts key requirements.",
    icon: Search,
    iconClassName: "landing-icon--issue",
  },
  {
    step: 3,
    title: "Engineering Plan",
    description: "AI generates a structured plan and breaks down tasks.",
    icon: ClipboardList,
    iconClassName: "landing-icon--planning",
  },
  {
    step: 4,
    title: "AI Development",
    description: "AI agents suggest code, implement solutions, and add tests.",
    icon: Code2,
    iconClassName: "landing-icon--coding",
  },
  {
    step: 5,
    title: "Review & Report",
    description: "AI reviews changes and generates detailed reports.",
    icon: FileCode2,
    iconClassName: "landing-icon--report",
  },
];

export const agents: AgentItem[] = [
  {
    title: "Coordinator Agent",
    description: "Orchestrates all agents, manages workflow, and ensures smooth execution.",
    icon: Bot,
    iconClassName: "landing-icon--coordinator",
  },
  {
    title: "Issue Analyzer",
    description: "Analyzes GitHub issues and extracts requirements and constraints.",
    icon: FileSearch,
    iconClassName: "landing-icon--issue",
  },
  {
    title: "Repository Analyzer",
    description: "Understands repository structure, dependencies, and architecture.",
    icon: FolderSearch,
    iconClassName: "landing-icon--repository",
  },
  {
    title: "Coding Agent",
    description: "Generates code suggestions, boilerplate, and implementation.",
    icon: Code2,
    iconClassName: "landing-icon--coding",
  },
  {
    title: "Testing Agent",
    description: "Creates unit tests, integration tests, and edge case scenarios.",
    icon: FlaskConical,
    iconClassName: "landing-icon--testing",
  },
];

export const githubBenefits = [
  "Repository analysis",
  "Issue and pull request access",
  "Secure GitHub OAuth",
];

export const technologyStack = [
  { label: "React", icon: Code2, className: "stack-react" },
  { label: "FastAPI", icon: FlaskConical, className: "stack-fastapi" },
  { label: "LangGraph", icon: GitBranch, className: "stack-langgraph" },
  { label: "GitHub", icon: FaGithub, className: "stack-github" },
];
