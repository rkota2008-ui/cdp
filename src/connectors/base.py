"""Base connector class for destination integrations."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog

logger = structlog.get_logger(__name__)


class BaseConnector(ABC):
    """Abstract base class for all destination connectors."""

    def __init__(self, config: Dict[str, Any]):
        """Initialize the connector.

        Args:
            config: Connector-specific configuration
        """
        self.config = config
        self.is_active = True

    @abstractmethod
    def send(self, recipient: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Send data to a single recipient.

        Args:
            recipient: Recipient identifier (email, phone, external_id, etc.)
            data: Data to send

        Returns:
            Result of the send operation
        """
        pass

    @abstractmethod
    def bulk_send(self, recipients: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Send data to multiple recipients in bulk.

        Args:
            recipients: List of recipient data dictionaries

        Returns:
            Aggregate result of the bulk send operation
        """
        pass

    @abstractmethod
    def test_connection(self) -> bool:
        """Test the connector connection.

        Returns:
            True if connection is successful
        """
        pass

    @abstractmethod
    def get_destination_type(self) -> str:
        """Get the destination type identifier.

        Returns:
            Destination type string
        """
        pass

    def validate_config(self) -> bool:
        """Validate the connector configuration.

        Returns:
            True if configuration is valid
        """
        try:
            required_fields = self._get_required_fields()
            for field in required_fields:
                if field not in self.config or not self.config[field]:
                    logger.warning(f"Missing required config field: {field}")
                    return False
            return True
        except NotImplementedError:
            # If no required fields defined, assume valid
            return True

    def _get_required_fields(self) -> List[str]:
        """Get list of required configuration fields.

        Returns:
            List of required field names
        """
        raise NotImplementedError("Subclasses must implement _get_required_fields")

    def log_operation(self, operation: str, success: bool, details: Optional[Dict[str, Any]] = None):
        """Log an operation for auditing.

        Args:
            operation: Name of the operation
            success: Whether the operation succeeded
            details: Optional additional details
        """
        log_data = {
            "connector_type": self.get_destination_type(),
            "operation": operation,
            "success": success,
            "timestamp": datetime.utcnow().isoformat(),
        }
        if details:
            log_data.update(details)

        if success:
            logger.info(f"{operation} completed", **log_data)
        else:
            logger.error(f"{operation} failed", **log_data)

    def transform_profile(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """Transform a customer profile for the destination.

        Args:
            profile: Raw customer profile from Snowflake

        Returns:
            Transformed profile suitable for the destination
        """
        # Default implementation - can be overridden by subclasses
        return profile
