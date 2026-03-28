from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "CBOM Crypto Risk Engine"
    database_url: str = "postgresql+psycopg://postgres:postgres@db:5432/cbom"
    policy_path: str = "policies/default_policy.yaml"
    auto_create_schema_on_startup: bool = False
    # Groq (Cyber AI chat) — https://console.groq.com
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    groq_vision_model: str = "meta-llama/llama-4-scout-17b-16e-instruct"


settings = Settings()
