"""Connectors package for CDP application."""

from src.connectors.base import BaseConnector
from src.connectors.snowflake import SnowflakeConnector
from src.connectors.sms_twilio import TwilioConnector
from src.connectors.esp_sendgrid import SendGridConnector
from src.connectors.paid_media_facebook import FacebookAdsConnector


def get_connector(connector_type: str, config: dict) -> BaseConnector:
    """Factory function to get connector instance by type.

    Args:
        connector_type: Type of connector (e.g., 'sms_twilio', 'esp_sendgrid')
        config: Connector configuration

    Returns:
        Connector instance

    Raises:
        ValueError: If connector type is not supported
    """
    connectors = {
        "sms_twilio": TwilioConnector,
        "sms_vonage": None,  # TODO: Implement Vonage connector
        "esp_sendgrid": SendGridConnector,
        "esp_mailgun": None,  # TODO: Implement Mailgun connector
        "esp_ses": None,  # TODO: Implement SES connector
        "paid_media_facebook": FacebookAdsConnector,
        "paid_media_google": None,  # TODO: Implement Google Ads connector
        "paid_media_linkedin": None,  # TODO: Implement LinkedIn Ads connector
        "webhook": None,  # TODO: Implement Webhook connector
    }

    connector_class = connectors.get(connector_type)
    if connector_class is None:
        raise ValueError(f"Unsupported connector type: {connector_type}")

    return connector_class(config)


__all__ = [
    "BaseConnector",
    "SnowflakeConnector",
    "TwilioConnector",
    "SendGridConnector",
    "FacebookAdsConnector",
    "get_connector",
]
