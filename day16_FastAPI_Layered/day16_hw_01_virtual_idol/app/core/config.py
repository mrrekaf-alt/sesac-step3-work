from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
PROFILES_DIR = DATA_DIR / "profiles"
DATABASE_PATH = PROJECT_DIR / "idol.db"
PHOTOS_DIR = PROJECT_DIR / "photos"


def find_env_file() -> Path | None:
    folders = [PROJECT_DIR, *PROJECT_DIR.parents]
    for folder in folders:
        if (folder / "업데이트.py").exists() and (folder / ".env").exists():
            return folder / ".env"
    for folder in folders:
        if (folder / ".env").exists():
            return folder / ".env"
    return None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=find_env_file(),
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,
    )

    upstage_api_key: SecretStr | None = None
    answer_model: str = "solar-mini-4-5"
    model_call_limit: int = 6
