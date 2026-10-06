from enum import Enum

from pydantic import BaseModel, Field


class FileRelevance(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class CandidateFile(BaseModel):
    path: str
    reason: str


class CandidateSelectionResult(BaseModel):
    """LLM call 1: which files (from the shown paths) to read."""

    files: list[CandidateFile]


class RelevantFile(BaseModel):
    path: str
    relevance: FileRelevance
    role: str = Field(description="What this file is responsible for.")
    reason: str = Field(description="Why it matters for this issue.")
    confidence: float = Field(ge=0.0, le=1.0)


class ProposedRelationship(BaseModel):
    source: str
    target: str
    description: str


class TaskFiles(BaseModel):
    task_id: str
    files: list[str]


class RepositoryAnalysisResult(BaseModel):
    """LLM call 2: understanding of the files that were actually read."""

    architecture_summary: str
    relevant_files: list[RelevantFile]
    relationships: list[ProposedRelationship]
    affected_areas: list[str]
    task_files: list[TaskFiles]
    confidence: float = Field(ge=0.0, le=1.0)


class FileRelationship(BaseModel):
    """A relationship backed by a real import statement."""

    source: str
    target: str
    kind: str = "imports"
    description: str = ""
