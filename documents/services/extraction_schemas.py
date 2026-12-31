from pydantic import BaseModel, Field


class Evidence(BaseModel):
    page_number: int
    quote: str


class Person(BaseModel):
    name: str
    roles: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class Organization(BaseModel):
    name: str
    evidence: list[Evidence] = Field(default_factory=list)


class Location(BaseModel):
    name: str
    evidence: list[Evidence] = Field(default_factory=list)


class DateMention(BaseModel):
    value: str
    evidence: list[Evidence] = Field(default_factory=list)


class Event(BaseModel):
    description: str
    date: str | None = None
    participants: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


class Claim(BaseModel):
    text: str
    attributed_to: str | None = None
    evidence: list[Evidence] = Field(default_factory=list)


class DocumentExtraction(BaseModel):
    people: list[Person] = Field(default_factory=list)
    organizations: list[Organization] = Field(default_factory=list)
    locations: list[Location] = Field(default_factory=list)
    dates: list[DateMention] = Field(default_factory=list)
    events: list[Event] = Field(default_factory=list)
    claims: list[Claim] = Field(default_factory=list)
