import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .models import Severity

CONFIG = ".repodoctor.toml"
DEFAULT_CHECKS = ["secrets", "dependencies", "docs", "quality", "testing", "ci", "maintenance"]
EXAMPLE = """analyzers = ["secrets", "dependencies", "docs", "quality", "testing", "ci", "maintenance"]
exclude = ["vendor/", "generated/"]
fail_on = "high"
max_file_bytes = 1048576
complexity = 10
"""


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid")
    analyzers: list[str] = Field(default_factory=lambda: DEFAULT_CHECKS.copy(), min_length=1)
    exclude: list[str] = Field(default_factory=list, max_length=200)
    fail_on: Severity | None = None
    max_file_bytes: int = Field(default=1048576, ge=1024, le=8388608)
    complexity: int = Field(default=10, ge=1, le=100)

    @field_validator("analyzers")
    @classmethod
    def known(cls, names: list[str]) -> list[str]:
        if set(names) - set(DEFAULT_CHECKS) or len(names) != len(set(names)):
            raise ValueError("Choose distinct built-in analyzers.")
        return names


def load(root: Path) -> Settings:
    path = root / CONFIG
    if path.is_symlink():
        raise ValueError("Config must be a regular file.")
    if not path.exists():
        return Settings()
    if not path.is_file() or path.stat().st_size > 65536:
        raise ValueError("Config must be a regular file under 64 KiB.")
    try:
        return Settings.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))
    except (ValueError, RecursionError) as error:
        raise ValueError(f"Invalid {CONFIG}. Check TOML syntax, keys and limits.") from error
