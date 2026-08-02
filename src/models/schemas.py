"""Data models for CDP application."""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class DestinationType(str, Enum):
    """Supported destination types."""

    SMS_TWILIO = "sms_twilio"
    SMS_VONAGE = "sms_vonage"
    ESP_SENDGRID = "esp_sendgrid"
    ESP_MAILGUN = "esp_mailgun"
    ESP_SES = "esp_ses"
    PAID_MEDIA_FACEBOOK = "paid_media_facebook"
    PAID_MEDIA_GOOGLE = "paid_media_google"
    PAID_MEDIA_LINKEDIN = "paid_media_linkedinn"
    WEBHOOK = "webhook"


class SyncStatus(str, Enum):
    """Sync job status."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Segment(BaseModel):
    """Customer segment model."""

    id: Optional[str] = None
    name: str
    description: Optional[str] = None
    snowflake_table: str
    snowflake_query: str
    primary_key: str = "id"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    is_active: bool = True

    class Config:
        json_schema_extra = {
            "example": {
                "name": "High Value Customers",
                "description": "Customers with LTV > $1000",
                "snowflake_table": "customers",
                "snowflake_query": "SELECT * FROM customers WHERE ltv > 1000",
                "primary_key": "customer_id",
            }
        }


class Destination(BaseModel):
    """Destination connector model."""

    id: Optional[str] = None
    name: str
    destination_type: DestinationType
    config: Dict[str, Any]
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Production SMS",
                "destination_type": "sms_twilio",
                "config": {
                    "account_sid": "ACxxxx",
                    "auth_token": "xxxx",
                    "from_number": "+1234567890",
                },
            }
        }


class SyncJob(BaseModel):
    """Sync job model."""

    id: Optional[str] = None
    segment_id: str
    destination_id: str
    status: SyncStatus = SyncStatus.PENDING
    records_processed: int = 0
    records_failed: int = 0
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        json_schema_extra = {
            "example": {
                "segment_id": "seg_123",
                "destination_id": "dest_456",
                "status": "pending",
            }
        }


class SyncRequest(BaseModel):
    """Request model for triggering a sync."""

    segment_id: str
    destination_id: str
    dry_run: bool = False

    class Config:
        json_schema_extra = {
            "example": {
                "segment_id": "seg_123",
                "destination_id": "dest_456",
                "dry_run": False,
            }
        }


class CustomerProfile(BaseModel):
    """Customer profile model from Snowflake."""

    id: str
    email: Optional[str] = None
    phone: Optional[str] = None
    external_ids: Optional[Dict[str, str]] = None
    attributes: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class SyncResult(BaseModel):
    """Result of a sync operation."""

    job_id: str
    status: SyncStatus
    records_processed: int
    records_failed: int
    errors: Optional[List[str]] = None
    duration_seconds: Optional[float] = None
