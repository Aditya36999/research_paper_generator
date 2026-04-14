import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))


class Settings(BaseSettings):
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "your-gemini-api-key")
    PDF_OUTPUT_DIR: str = os.getenv("PDF_OUTPUT_DIR", "./app/static/")
    LOG_LEVEL: str      = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
