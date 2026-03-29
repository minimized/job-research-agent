import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    tavily_api_key: str
    google_api_key: str
    gemini_model: str = "gemini-2.5-flash"
    tavily_max_results: int = 5
    output_dir: str = "outputs"



def get_settings() -> Settings:
    tavily_api_key = os.getenv("TAVILY_API_KEY", "").strip()
    google_api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    tavily_max_results = int(os.getenv("TAVILY_MAX_RESULTS", "5"))
    output_dir = os.getenv("OUTPUT_DIR", "outputs").strip() or "outputs"

    missing = []
    if not tavily_api_key:
        missing.append("TAVILY_API_KEY")
    if not google_api_key:
        missing.append("GOOGLE_API_KEY")

    if missing:
        names = ", ".join(missing)
        raise RuntimeError(
            f"Missing required environment variables: {names}. "
            "Create a .env file or export them in your shell."
        )

    return Settings(
        tavily_api_key=tavily_api_key,
        google_api_key=google_api_key,
        gemini_model=gemini_model,
        tavily_max_results=tavily_max_results,
        output_dir=output_dir,
    )
