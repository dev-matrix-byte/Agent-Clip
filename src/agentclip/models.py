"""Shared Pydantic data contracts for the AgentClip pipeline."""

from pydantic import BaseModel, Field


class Word(BaseModel):
    """Single transcribed word with timestamps in seconds."""

    text: str
    start: float = Field(ge=0.0)
    end: float = Field(ge=0.0)
    confidence: float | None = None


class ViralityBreakdown(BaseModel):
    """Detailed virality score breakdown (sub-scores 1-5 + objective adjustments)."""

    hook: int = Field(ge=1, le=5)
    payoff: int = Field(ge=1, le=5)
    emotion: int = Field(ge=1, le=5)
    clarity: int = Field(ge=1, le=5)
    duration_penalty: int = 0
    weak_start_penalty: int = 0
    energy_bonus: int = 0
    total: int = Field(ge=0, le=100)


class ClipCandidate(BaseModel):
    """Candidate short-form clip selected by AI or heuristic fallback."""

    title: str
    hook: str = ""
    start: float = Field(ge=0.0)
    end: float = Field(gt=0.0)
    score: int = Field(ge=0, le=100)
    reason: str = ""
    virality: ViralityBreakdown | None = None


class KeepSegment(BaseModel):
    """Maps an original video segment onto the silence-trimmed clip timeline."""

    orig_start: float = Field(ge=0.0)
    orig_end: float = Field(gt=0.0)
    new_start: float = Field(ge=0.0)

    @property
    def duration(self) -> float:
        return max(0.0, self.orig_end - self.orig_start)


class RenderedClip(BaseModel):
    """Metadata for a final exported vertical clip."""

    index: int
    title: str
    path: str
    duration: float
    score: int
    reason: str = ""
    virality: ViralityBreakdown | None = None


class PipelineSummary(BaseModel):
    """Top-level run summary written to output/<video_id>/summary.json."""

    video_id: str
    source_url: str
    clips: list[RenderedClip] = Field(default_factory=list)
