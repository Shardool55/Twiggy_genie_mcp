from pydantic import Field
from pydantic_settings import BaseSettings,SettingsConfigDict

class Settings(BaseSettings):
    app_name: str ="Twiggy Genie MCP"
    debug:bool= False
    database_url: str

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    avg_speed_kmph: float = Field(default=20,gt=0)
    handoff_minutes: float = Field(default=5,ge=0)

    model_config=SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

settings=Settings()