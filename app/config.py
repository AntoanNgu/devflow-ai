from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str 
    max_files: int = 500

    jwt_secret_key: str 
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    openai_api_key: str 
    embedding_model: str = "text-embedding-3-small"

    chat_model: str = "gpt-5.6-luna"

settings = Settings()
