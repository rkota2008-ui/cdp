"""Configuration management for CDP application."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class SnowflakeSettings(BaseSettings):
    """Snowflake connection settings."""

    account: str
    user: str
    password: str
    database: str
    schema: str
    warehouse: str

    class Config:
        env_prefix = "SNOWFLAKE_"


class RedisSettings(BaseSettings):
    """Redis connection settings."""

    url: str = "redis://localhost:6379/0"

    class Config:
        env_prefix = "REDIS_"


class TwilioSettings(BaseSettings):
    """Twilio SMS settings."""

    account_sid: str = ""
    auth_token: str = ""

    class Config:
        env_prefix = "TWILIO_"


class SendGridSettings(BaseSettings):
    """SendGrid ESP settings."""

    api_key: str = ""

    class Config:
        env_prefix = "SENDGRID_"


class FacebookSettings(BaseSettings):
    """Facebook Ads settings."""

    access_token: str = ""

    class Config:
        env_prefix = "FACEBOOK_"


class GoogleAdsSettings(BaseSettings):
    """Google Ads settings."""

    developer_token: str = ""
    client_id: str = ""
    client_secret: str = ""
    refresh_token: str = ""

    class Config:
        env_prefix = "GOOGLE_ADS_"


class LinkedInSettings(BaseSettings):
    """LinkedIn Ads settings."""

    access_token: str = ""

    class Config:
        env_prefix = "LINKEDIN_"


class AppSettings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_env: str = "development"
    log_level: str = "INFO"

    # Snowflake
    snowflake_account: str
    snowflake_user: str
    snowflake_password: str
    snowflake_database: str
    snowflake_schema: str
    snowflake_warehouse: str

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Twilio
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""

    # SendGrid
    sendgrid_api_key: str = ""

    # Facebook
    facebook_access_token: str = ""

    # Google Ads
    google_ads_developer_token: str = ""
    google_ads_client_id: str = ""
    google_ads_client_secret: str = ""
    google_ads_refresh_token: str = ""

    # LinkedIn
    linkedin_access_token: str = ""

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    def get_snowflake_config(self) -> dict:
        """Get Snowflake connection configuration."""
        return {
            "account": self.snowflake_account,
            "user": self.snowflake_user,
            "password": self.snowflake_password,
            "database": self.snowflake_database,
            "schema": self.snowflake_schema,
            "warehouse": self.snowflake_warehouse,
        }


# Global settings instance
settings = AppSettings()
