from pydantic import Field
from pydantic_settings import BaseSettings,SettingsConfigDict

class Settings(BaseSettings):
    app_name: str ="Twiggy Genie MCP"
    debug:bool= False
    database_url: str

    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    eval_token_expire_minutes: int = 60*24*7

    avg_speed_kmph: float = Field(default=20,gt=0)
    handoff_minutes: float = Field(default=5,ge=0)

    #1 = real time, 60 = an hour of delivery passes in a minute
    sim_time_scale: float = Field(default=1,gt=0)

    openrouter_api_key: str=""
    groq_api_key: str=""

    #tried from left to right. A model without a key is skipped, a busy one falls through to the next
    llm_models: str=(
        "openrouter|prime-intellect/intellect-4:free,"
        "groq|openai/gpt-oss-120b,"
        "groq|qwen/qwen3.8-27b,"
        "groq|openai/gpt-oss-20b,"
        "openrouter|nvidia/nemotron-3.5-lightning:free,"
        "openrouter|z-ai/glm-5.3:free"
    )

    model_config=SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

settings=Settings()