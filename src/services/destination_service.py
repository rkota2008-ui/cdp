"""Destination service for managing outbound connectors."""

from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import structlog

from src.models.schemas import Destination, DestinationType
from src.connectors import get_connector, BaseConnector

logger = structlog.get_logger(__name__)


class DestinationService:
    """Service for managing destination connectors."""

    def __init__(self):
        """Initialize destination service."""
        self._destinations: Dict[str, Destination] = {}  # In-memory storage (replace with DB in production)

    def create_destination(self, destination: Destination) -> Destination:
        """Create a new destination.

        Args:
            destination: Destination model to create

        Returns:
            Created destination with ID
        """
        destination.id = str(uuid.uuid4())
        destination.created_at = datetime.utcnow()
        destination.updated_at = datetime.utcnow()

        # Validate the connector configuration
        try:
            connector = self.get_connector_instance(destination.id)
            if not connector.validate_config():
                raise ValueError("Invalid destination configuration")
        except ValueError as e:
            raise e

        self._destinations[destination.id] = destination
        logger.info("Destination created", destination_id=destination.id, name=destination.name)
        return destination

    def get_destination(self, destination_id: str) -> Optional[Destination]:
        """Get a destination by ID.

        Args:
            destination_id: Destination ID

        Returns:
            Destination if found, None otherwise
        """
        return self._destinations.get(destination_id)

    def list_destinations(self, active_only: bool = True, destination_type: Optional[str] = None) -> List[Destination]:
        """List all destinations.

        Args:
            active_only: If True, only return active destinations
            destination_type: Optional filter by destination type

        Returns:
            List of destinations
        """
        destinations = list(self._destinations.values())
        
        if active_only:
            destinations = [d for d in destinations if d.is_active]
        
        if destination_type:
            destinations = [d for d in destinations if d.destination_type.value == destination_type]
        
        return destinations

    def update_destination(self, destination_id: str, updates: Dict[str, Any]) -> Optional[Destination]:
        """Update a destination.

        Args:
            destination_id: Destination ID to update
            updates: Dictionary of fields to update

        Returns:
            Updated destination if found, None otherwise
        """
        destination = self._destinations.get(destination_id)
        if not destination:
            return None

        for key, value in updates.items():
            if hasattr(destination, key):
                setattr(destination, key, value)

        destination.updated_at = datetime.utcnow()
        logger.info("Destination updated", destination_id=destination_id)
        return destination

    def delete_destination(self, destination_id: str) -> bool:
        """Delete a destination.

        Args:
            destination_id: Destination ID to delete

        Returns:
            True if deleted, False if not found
        """
        if destination_id in self._destinations:
            del self._destinations[destination_id]
            logger.info("Destination deleted", destination_id=destination_id)
            return True
        return False

    def activate_destination(self, destination_id: str) -> Optional[Destination]:
        """Activate a destination.

        Args:
            destination_id: Destination ID to activate

        Returns:
            Updated destination if found, None otherwise
        """
        return self.update_destination(destination_id, {"is_active": True})

    def deactivate_destination(self, destination_id: str) -> Optional[Destination]:
        """Deactivate a destination.

        Args:
            destination_id: Destination ID to deactivate

        Returns:
            Updated destination if found, None otherwise
        """
        return self.update_destination(destination_id, {"is_active": False})

    def get_connector_instance(self, destination_id: str) -> Optional[BaseConnector]:
        """Get a connector instance for a destination.

        Args:
            destination_id: Destination ID

        Returns:
            Connector instance if found, None otherwise
        """
        destination = self.get_destination(destination_id)
        if not destination:
            return None

        try:
            return get_connector(destination.destination_type.value, destination.config)
        except ValueError as e:
            logger.error("Failed to get connector", destination_id=destination_id, error=str(e))
            return None

    def test_destination(self, destination_id: str) -> Dict[str, Any]:
        """Test a destination connection.

        Args:
            destination_id: Destination ID to test

        Returns:
            Test result with success status and any errors
        """
        connector = self.get_connector_instance(destination_id)
        if not connector:
            return {"success": False, "error": "Destination not found"}

        try:
            is_connected = connector.test_connection()
            return {
                "success": is_connected,
                "message": "Connection successful" if is_connected else "Connection failed",
            }
        except Exception as e:
            logger.error("Destination test failed", destination_id=destination_id, error=str(e))
            return {"success": False, "error": str(e)}

    def get_destinations_by_type(self, destination_type: DestinationType) -> List[Destination]:
        """Get all destinations of a specific type.

        Args:
            destination_type: Type of destination

        Returns:
            List of destinations of the specified type
        """
        return [d for d in self._destinations.values() if d.destination_type == destination_type]
