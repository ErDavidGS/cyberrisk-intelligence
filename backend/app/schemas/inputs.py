from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict

class LoginInput(BaseModel):
    email: str
    password: str

class PasswordRecoveryInput(BaseModel):
    email: str

class ResetPasswordInput(BaseModel):
    token: str
    new_password: str = Field(min_length=12, max_length=128)

class AssetInput(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    hostname: str = ''
    ip_address: str = ''
    asset_type: str = 'server'
    owner: str = ''
    environment: str = 'production'
    criticality: int = Field(default=3, ge=1, le=5)
    status: str = 'active'

class VulnerabilityInput(BaseModel):
    cve_id: str
    title: str = ''
    description: str = ''
    cvss: float | None = Field(default=None, ge=0, le=10)
    severity: str = 'unknown'

class AssetVulnerabilityInput(BaseModel):
    asset_id: int = Field(ge=1)
    vulnerability_id: int = Field(ge=1)
    status: str = 'open'
    notes: str = ''

class AskInput(BaseModel):
    question: str = Field(min_length=3, max_length=3000)

class ChatInput(AskInput):
    language: str = Field(default='es', pattern='^(es|en)$')
    channel: str = Field(default='text', pattern='^(text|voice)$')

class RunFlowInput(BaseModel):
    question: str = Field(min_length=3, max_length=3000)

class NavigationInput(BaseModel):
    module: str = Field(min_length=1, max_length=80)
    action: str = Field(pattern='^(enter|leave)$')

class ReportInput(BaseModel):
    kind: str = Field(pattern='^(operational|management|audit)$')
    format: str = Field(pattern='^(pdf|docx|xlsx)$')
    language: str = Field(default='en', pattern='^(es|en)$')
    date_from: str | None = None
    date_to: str | None = None

class AccountInput(BaseModel):
    email: str
    full_name: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=12, max_length=128)
    role_id: int
    active: bool = True

class AssignRoleInput(BaseModel):
    role_id: int

class PermissionsInput(BaseModel):
    codes: list[str]
