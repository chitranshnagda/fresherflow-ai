from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

Short = Annotated[str, Field(max_length=120)]
Identifier = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]
Money = Annotated[int, Field(ge=0, le=100_000_000)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Profile(Strict):
    name: Short = ""
    education: Short = ""
    graduation: int | None = Field(default=None, ge=1950, le=2100)
    locations: list[Short] = Field(default_factory=list, max_length=20)
    skills: list[Short] = Field(default_factory=list, max_length=60)
    annual_ctc: Money = 0
    stipend: Money = 0
    interests: list[Literal["Full-time", "Internship"]] = Field(default_factory=list, max_length=2)
    placement: bool = False
    resume: str = Field(default="", max_length=12_000)


class Search(Strict):
    query: Short = ""
    location: Short = ""
    kind: Literal["", "Full-time", "Internship"] = ""
    mode: Literal["", "Remote", "Hybrid", "On-site", "Unspecified"] = ""
    recommended: bool = False
    category: Literal["", "Jobs", "Placement drives", "Walk-ins", "Government", "Referrals"] = ""


class Application(Strict):
    job_id: Identifier
    stage: Literal["Preparing", "Applied", "Interview", "Offer", "Closed"] = "Preparing"
    notes: str = Field(default="", max_length=1000)


class WorkspaceState(Strict):
    profile: Profile = Field(default_factory=Profile)
    saved: list[Identifier] = Field(default_factory=list, max_length=500)
    searches: list[Search] = Field(default_factory=list, max_length=30)
    applications: list[Application] = Field(default_factory=list, max_length=500)
    blacklist: list[Short] = Field(default_factory=list, max_length=100)
    progress: list[Short] = Field(default_factory=list, max_length=100)


class AIRequest(Strict):
    action: Literal["career", "cover", "interview", "feedback", "resume"]
    prompt: str = Field(default="", max_length=4000)
    job_id: Identifier | None = None


class LinkRequest(Strict):
    url: HttpUrl


class AlertRequest(Strict):
    cadence: Literal["off", "instant", "daily", "weekly"]


class ResumeText(Strict):
    text: str = Field(min_length=1, max_length=12000)


class SemanticSearch(Strict):
    query: str = Field(min_length=2, max_length=240)
