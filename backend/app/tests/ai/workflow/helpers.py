from ai.agents.engineering_planner.schemas import EngineeringPlanResult
from ai.agents.issue_analyzer.schemas import IssueAnalysisResult
from ai.agents.repository_analyzer.schemas import (
    CandidateFile,
    CandidateSelectionResult,
    ProposedRelationship,
    RelevantFile,
    RepositoryAnalysisResult,
    TaskFiles,
)
from ai.context.issue_context import RepositoryContext
from ai.graph.devpilot_graph import initial_state
from ai.llm.base import LLMClient
from ai.tools.repository_source import (
    FileContent,
    RepositorySourceError,
    RepositoryTree,
    TreeEntry,
)

REPOSITORY = RepositoryContext(
    owner="acme",
    name="shop",
    full_name="acme/shop",
    description="Demo shop",
    language="TypeScript",
    default_branch="main",
)

AUTH_FORM = "src/components/AuthForm.tsx"
LOGIN_SCREEN = "src/screens/LoginScreen.tsx"
AUTH_SERVICE = "src/services/authService.ts"
AUTH_STORE = "src/store/authStore.ts"

FILES = {
    LOGIN_SCREEN: 'import AuthForm from "../components/AuthForm";\nexport const LoginScreen = () => {\n  return <AuthForm />;\n}\n',
    AUTH_FORM: 'import { login } from "../services/authService";\nexport function AuthForm() {\n  const submitPassword = (password: string) => login(password);\n  return null;\n}\n',
    AUTH_SERVICE: 'import { useAuthStore } from "../store/authStore";\nexport async function login(password: string) {\n  useAuthStore.getState().setUser(password.trim());\n}\n',
    AUTH_STORE: "export const useAuthStore = create(() => ({ user: null }));\n",
    "src/screens/HomeScreen.tsx": "export const HomeScreen = () => null;\n",
    "src/utils/date.ts": "export const today = () => new Date();\n",
    "package.json": '{"name": "shop"}',
    "README.md": "# shop",
    "node_modules/x/index.js": "module.exports = 1;",
}

# Kept for tests that only need a flat path list.
PATHS = list(FILES)


def tree_entries(files: dict[str, str] | None = None) -> list[TreeEntry]:
    return [TreeEntry(path, len(text)) for path, text in (files or FILES).items()]


class FakeSource:
    """In-memory RepositorySource that records which files were fetched."""

    def __init__(self, files=None, *, tree_error=None, file_errors=None, extra_entries=None):
        self.files = files if files is not None else dict(FILES)
        self.tree_error = tree_error
        self.file_errors = file_errors or {}
        self.extra_entries = extra_entries or []
        self.fetched: list[str] = []
        self.read_files: dict[str, str] = {}

    async def load_tree(self, repository):
        if self.tree_error:
            raise self.tree_error
        return RepositoryTree(entries=tree_entries(self.files) + self.extra_entries)

    async def load_file(self, repository, path):
        self.fetched.append(path)
        if path in self.file_errors:
            raise self.file_errors[path]
        if path not in self.files:
            raise RepositorySourceError("missing")
        self.read_files[path] = self.files[path]
        return FileContent(path, self.files[path], len(self.files[path]))

    async def close(self):
        return None


class ScriptedLLM(LLMClient):
    """LLMClient returning prepared results; records every prompt."""

    def __init__(self, selection=None, analysis=None, error=None):
        self.selection = selection
        self.analysis = analysis
        self.error = error
        self.calls: list[tuple[str, str]] = []

    @property
    def model_name(self) -> str:
        return "scripted-model"

    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        self.calls.append((response_model.__name__, user_prompt))

        if self.error:
            raise self.error
        if response_model is CandidateSelectionResult:
            return self.selection
        if response_model is RepositoryAnalysisResult:
            return self.analysis
        raise NotImplementedError(response_model)


def good_selection() -> CandidateSelectionResult:
    return CandidateSelectionResult(
        files=[
            CandidateFile(path=LOGIN_SCREEN, reason="Login entry point"),
            CandidateFile(path=AUTH_FORM, reason="Handles password submit"),
            CandidateFile(path=AUTH_SERVICE, reason="Sends the login request"),
            CandidateFile(path=AUTH_STORE, reason="Holds auth state"),
            CandidateFile(path="src/ghost.ts", reason="does not exist"),
        ]
    )


def good_analysis() -> RepositoryAnalysisResult:
    return RepositoryAnalysisResult(
        architecture_summary="Login UI calls an auth service that updates the auth store.",
        relevant_files=[
            RelevantFile(path=AUTH_FORM, relevance="high", role="Password submission", reason="Crash path", confidence=0.9),
            RelevantFile(path=AUTH_SERVICE, relevance="high", role="Auth request", reason="Receives the password", confidence=0.8),
            RelevantFile(path=LOGIN_SCREEN, relevance="medium", role="UI entry point", reason="Renders the form", confidence=0.7),
            RelevantFile(path=AUTH_STORE, relevance="low", role="Auth state", reason="Stores the user", confidence=0.5),
            RelevantFile(path="src/ghost.ts", relevance="high", role="x", reason="x", confidence=0.9),
        ],
        relationships=[
            ProposedRelationship(source=AUTH_FORM, target=AUTH_SERVICE, description="Form calls login()"),
            ProposedRelationship(source=LOGIN_SCREEN, target=AUTH_STORE, description="invented link"),
        ],
        affected_areas=["login flow", "login flow", " auth state "],
        task_files=[
            TaskFiles(task_id="T1", files=[AUTH_FORM, AUTH_SERVICE, "src/ghost.ts"]),
            TaskFiles(task_id="T9", files=[AUTH_FORM]),
        ],
        confidence=0.82,
    )


def task(task_id, *, deps=None, type_="backend", priority="medium", title=None):
    return {
        "id": task_id,
        "title": title or f"Task {task_id} login password",
        "description": "Do the work.",
        "type": type_,
        "priority": priority,
        "dependencies": deps or [],
        "estimated_complexity": "small",
    }


def make_plan(tasks=None):
    return EngineeringPlanResult.model_validate(
        {
            "summary": "Fix the login crash.",
            "approach": "Guard the password handling.",
            "tasks": tasks
            or [
                task("T1", title="Fix password handling in AuthForm"),
                task("T2", deps=["T1"], type_="frontend", title="Update login screen"),
                task("T3", deps=["T2"], type_="testing", title="Add login tests"),
            ],
            "testing_strategy": ["Submit the login form."],
        }
    )


def make_analysis():
    return IssueAnalysisResult(
        problem_summary="Login crashes after entering the password.",
        possible_cause="Password value is mishandled.",
        severity="high",
        affected_areas=["login form", "auth service"],
        recommendations=["Guard null passwords."],
    )


def make_state(*, approval="approved", plan_status="completed", plan=None):
    return initial_state(
        run_id="run-1",
        repository=REPOSITORY,
        issue={"number": 7, "title": "Login screen crashes", "labels": ["bug"]},
        analysis=make_analysis(),
        plan=plan or make_plan(),
        plan_status=plan_status,
        approval_status=approval,
    )
