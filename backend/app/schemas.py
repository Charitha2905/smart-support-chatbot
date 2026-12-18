from pydantic import BaseModel, EmailStr, Field, ConfigDict


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None


class TicketRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    conversation_id: str | None = None
    subject: str = Field(min_length=3, max_length=180)
    description: str = Field(min_length=5, max_length=5000)


class TicketStatusRequest(BaseModel):
    status: str = Field(pattern="^(open|in_progress|resolved|closed)$")


class TicketPriorityRequest(BaseModel):
    priority: str = Field(pattern="^(low|normal|high|urgent)$")
