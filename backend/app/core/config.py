"""Application configuration."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ALLOWED_AGENT_MODES = frozenset({"mock"})
ALLOWED_PIPELINE_VERSIONS = frozenset({"phase1", "phase2"})
ALLOWED_RETRIEVAL_MODES = frozenset({"mock", "disabled", "live_optional"})
ALLOWED_ENVIRONMENTS = frozenset({"local", "staging", "production"})
ALLOWED_AUTH_MODES = frozenset({"disabled", "internal_token"})


def _default_project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _env_bool(value) -> bool:  # noqa: ANN001
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("1", "true", "yes", "on")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "sqlite:///./fasting_drink_research.db"
    project_root: Path = Path()
    agent_mode: str = "mock"
    pipeline_version: str = "phase1"
    enable_pilot_upload: bool = False
    enable_evidence_v2_preview: bool = False
    enable_export_claim_guards: bool = False
    retrieval_mode: str = "mock"
    retrieval_timeout_seconds: float = 15.0
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    # Phase 17 — internal auth (defaults preserve local unauthenticated dev)
    environment: str = "local"
    require_auth: bool = False
    auth_mode: str = "disabled"
    internal_api_token: str | None = None
    internal_api_token_role: str = "internal_researcher"
    internal_api_tokens_json: str | None = None
    auth_bypass_local_only: bool = True

    @field_validator("retrieval_mode", mode="before")
    @classmethod
    def normalize_retrieval_mode(cls, v: str) -> str:
        return str(v).strip().lower() if v is not None else "mock"

    @field_validator("agent_mode", mode="before")
    @classmethod
    def normalize_agent_mode(cls, v: str) -> str:
        return str(v).strip().lower() if v is not None else "mock"

    @field_validator("pipeline_version", mode="before")
    @classmethod
    def normalize_pipeline_version(cls, v: str) -> str:
        return str(v).strip().lower() if v is not None else "phase1"

    @field_validator("enable_pilot_upload", mode="before")
    @classmethod
    def parse_enable_pilot_upload(cls, v):  # noqa: ANN001
        if v is None:
            return False
        return _env_bool(v)

    @field_validator("enable_evidence_v2_preview", mode="before")
    @classmethod
    def parse_enable_evidence_v2_preview(cls, v):  # noqa: ANN001
        if v is None:
            return False
        return _env_bool(v)

    @field_validator("enable_export_claim_guards", mode="before")
    @classmethod
    def parse_enable_export_claim_guards(cls, v):  # noqa: ANN001
        if v is None:
            return False
        return _env_bool(v)

    @field_validator("environment", mode="before")
    @classmethod
    def normalize_environment(cls, v: str) -> str:
        return str(v).strip().lower() if v is not None else "local"

    @field_validator("auth_mode", mode="before")
    @classmethod
    def normalize_auth_mode(cls, v: str) -> str:
        return str(v).strip().lower() if v is not None else "disabled"

    @field_validator("require_auth", mode="before")
    @classmethod
    def parse_require_auth(cls, v):  # noqa: ANN001
        if v is None:
            return False
        return _env_bool(v)

    @field_validator("auth_bypass_local_only", mode="before")
    @classmethod
    def parse_auth_bypass_local_only(cls, v):  # noqa: ANN001
        if v is None:
            return True
        return _env_bool(v)

    @field_validator("internal_api_token", mode="before")
    @classmethod
    def empty_token_to_none(cls, v):  # noqa: ANN001
        if v is None or (isinstance(v, str) and not str(v).strip()):
            return None
        return str(v).strip()

    def model_post_init(self, __context) -> None:
        if not self.project_root or str(self.project_root) == ".":
            object.__setattr__(self, "project_root", _default_project_root())

    def validate_runtime(self) -> None:
        if self.agent_mode not in ALLOWED_AGENT_MODES:
            raise NotImplementedError(
                f"AGENT_MODE={self.agent_mode!r} is not implemented. "
                f"Only {sorted(ALLOWED_AGENT_MODES)} are supported."
            )
        if self.pipeline_version not in ALLOWED_PIPELINE_VERSIONS:
            raise ValueError(
                f"PIPELINE_VERSION={self.pipeline_version!r} is invalid. "
                f"Use one of: {sorted(ALLOWED_PIPELINE_VERSIONS)}"
            )
        if self.retrieval_mode not in ALLOWED_RETRIEVAL_MODES:
            raise ValueError(
                f"RETRIEVAL_MODE={self.retrieval_mode!r} is invalid. "
                f"Use one of: {sorted(ALLOWED_RETRIEVAL_MODES)}"
            )
        self._validate_auth_config()

    def _validate_auth_config(self) -> None:
        from app.auth.roles import parse_role
        from app.auth.tokens import build_token_role_map

        if self.environment not in ALLOWED_ENVIRONMENTS:
            raise ValueError(
                f"ENVIRONMENT={self.environment!r} is invalid. "
                f"Use one of: {sorted(ALLOWED_ENVIRONMENTS)}"
            )
        if self.auth_mode not in ALLOWED_AUTH_MODES:
            raise ValueError(
                f"AUTH_MODE={self.auth_mode!r} is invalid. "
                f"Use one of: {sorted(ALLOWED_AUTH_MODES)}"
            )

        if self.internal_api_token_role:
            parse_role(self.internal_api_token_role)

        is_prod_like = self.environment in ("staging", "production")

        if is_prod_like and not self.require_auth:
            raise ValueError(
                f"REQUIRE_AUTH must be true when ENVIRONMENT={self.environment!r}"
            )
        if is_prod_like and self.auth_mode == "disabled":
            raise ValueError(
                f"AUTH_MODE cannot be disabled when ENVIRONMENT={self.environment!r}"
            )
        if self.environment == "production" and self.auth_bypass_local_only and not self.require_auth:
            raise ValueError(
                "AUTH_BYPASS_LOCAL_ONLY cannot be used with REQUIRE_AUTH=false in production"
            )

        if is_prod_like and (
            self.enable_evidence_v2_preview or self.enable_export_claim_guards
        ) and not self.require_auth:
            raise ValueError(
                "Internal preview/export guard flags require REQUIRE_AUTH=true "
                f"when ENVIRONMENT={self.environment!r}"
            )

        if self.require_auth and self.auth_mode == "internal_token":
            token_map = build_token_role_map(self)
            if not token_map:
                raise ValueError(
                    "REQUIRE_AUTH=true with AUTH_MODE=internal_token requires "
                    "INTERNAL_API_TOKEN or INTERNAL_API_TOKENS_JSON"
                )

    @property
    def docs_dir(self) -> Path:
        return self.project_root / "docs"

    @property
    def product_brief_path(self) -> Path:
        return self.docs_dir / "product" / "fasting_drink_product_brief.md"

    @property
    def seed_ingredients_path(self) -> Path:
        return self.docs_dir / "data" / "seed_ingredients.csv"

    @property
    def scoring_rubric_path(self) -> Path:
        return self.docs_dir / "scoring" / "ingredient_scoring_rubric.md"

    @property
    def compliance_guardrails_path(self) -> Path:
        return self.docs_dir / "compliance" / "australia_claim_guardrails.md"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_runtime()
    return settings
