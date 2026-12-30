from pydantic import BaseModel, Field, model_validator
import uuid

class JobRequirement(BaseModel):
    requirement_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    name: str
    category: str
    requirement_type: str = "skill"
    mandatory: bool = True
    importance: float = Field(default=1.0, ge=0.0)
    normalized_skill: str | None = None
    description: str | None = None
    mandatory_or_preferred: str = "mandatory"

    @model_validator(mode="after")
    def sync_mandatory(self) -> "JobRequirement":
        if self.mandatory_or_preferred.lower() == "preferred":
            self.mandatory = False
        return self

r = JobRequirement(name="Docker", category="skill", mandatory_or_preferred="preferred")
print("mandatory:", r.mandatory)
