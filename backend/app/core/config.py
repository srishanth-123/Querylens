from pydantic import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "QueryLens"
    API_V1_STR: str = "/api"

    class Config:
        env_file = ".env"


settings = Settings()
