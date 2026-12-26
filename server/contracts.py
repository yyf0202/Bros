"""Public JSON vocabulary. Reject unknown keys rather than silently accepting policy changes."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from updater import VERSION_RE

Id = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_-]{1,80}$")]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Role = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)]
Provider = Literal["local", "codex", "agy", "gemini", "kimi", "api"]
Version = Annotated[str, StringConstraints(pattern="^" + VERSION_RE.pattern + "$")]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Bot(Body):
    name: Name
    role: Role


class Project(Body):
    name: Name
    team: list[Id] = Field(min_length=1, max_length=100)


class Change(Body):
    name: Name | None = None
    team: list[Id] | None = Field(default=None, min_length=1, max_length=100)


class Thread(Body):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
    project_id: Id | None = None
    bot_id: Id


class Memory(Body):
    scope: Literal["global", "project", "bot", "private", "project_bot"]
    project_id: Id | None = None
    bot_id: Id | None = None
    text: Role


class Send(Body):
    request_id: Id
    bot_id: Id
    node_id: Id
    provider: Provider
    model: str = Field(default="", pattern=r"^[A-Za-z0-9_.:/-]{0,100}$")
    text: str = Field(min_length=1, max_length=12000)
    use_memory: bool = False
    reviewer_id: Id | None = None
    allow_paid: bool = False
    preview_node_id: Id | None = None


class Poll(Body):
    providers: list[Provider] = Field(min_length=1, max_length=10)
    version: Version = "0.0.0"
    auto_update: bool | None = None
    managed: bool | None = None


class Pair(Poll):
    name: Name
    code: str = Field(min_length=8, max_length=120)


class Ticket(Body):
    run_id: Id
    lease: Id


class Beat(Ticket):
    stage: Literal["started", "running", "responding"]


class Receipt(Ticket):
    status: Literal["succeeded", "failed", "cancelled"]
    output: str = Field(default="", max_length=80000)
    error: str = Field(default="", max_length=512)


class Window(Body):
    label: str = Field(min_length=1, max_length=100)
    remaining: float | None = Field(ge=0, le=100, allow_inf_nan=False)
    reset: float | None = Field(default=None, ge=0, lt=10**11, allow_inf_nan=False)


class Quota(Body):
    ticket: Id
    at: float = Field(ge=0, allow_inf_nan=False)
    providers: dict[Literal["codex", "agy"], list[Window]]
