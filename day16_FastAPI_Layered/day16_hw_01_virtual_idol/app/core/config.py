from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / "data"
PROFILES_DIR = DATA_DIR / "profiles"
DATABASE_PATH = PROJECT_DIR / "idol.db"
