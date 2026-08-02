"""Segment service for managing customer segments."""

from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import structlog

from src.models.schemas import Segment
from src.connectors.snowflake import SnowflakeConnector

logger = structlog.get_logger(__name__)


class SegmentService:
    """Service for managing customer segments from Snowflake."""

    def __init__(self, snowflake_connector: Optional[SnowflakeConnector] = None):
        """Initialize segment service.

        Args:
            snowflake_connector: Optional Snowflake connector instance
        """
        self.snowflake = snowflake_connector or SnowflakeConnector()
        self._segments: Dict[str, Segment] = {}  # In-memory storage (replace with DB in production)

    def create_segment(self, segment: Segment) -> Segment:
        """Create a new segment.

        Args:
            segment: Segment model to create

        Returns:
            Created segment with ID
        """
        segment.id = str(uuid.uuid4())
        segment.created_at = datetime.utcnow()
        segment.updated_at = datetime.utcnow()

        # Validate the query before saving
        validation = self.snowflake.validate_query(segment.snowflake_query)
        if not validation["valid"]:
            raise ValueError(f"Invalid segment query: {validation['error']}")

        self._segments[segment.id] = segment
        logger.info("Segment created", segment_id=segment.id, name=segment.name)
        return segment

    def get_segment(self, segment_id: str) -> Optional[Segment]:
        """Get a segment by ID.

        Args:
            segment_id: Segment ID

        Returns:
            Segment if found, None otherwise
        """
        return self._segments.get(segment_id)

    def list_segments(self, active_only: bool = True) -> List[Segment]:
        """List all segments.

        Args:
            active_only: If True, only return active segments

        Returns:
            List of segments
        """
        segments = list(self._segments.values())
        if active_only:
            segments = [s for s in segments if s.is_active]
        return segments

    def update_segment(self, segment_id: str, updates: Dict[str, Any]) -> Optional[Segment]:
        """Update a segment.

        Args:
            segment_id: Segment ID to update
            updates: Dictionary of fields to update

        Returns:
            Updated segment if found, None otherwise
        """
        segment = self._segments.get(segment_id)
        if not segment:
            return None

        for key, value in updates.items():
            if hasattr(segment, key):
                setattr(segment, key, value)

        segment.updated_at = datetime.utcnow()
        logger.info("Segment updated", segment_id=segment_id)
        return segment

    def delete_segment(self, segment_id: str) -> bool:
        """Delete a segment.

        Args:
            segment_id: Segment ID to delete

        Returns:
            True if deleted, False if not found
        """
        if segment_id in self._segments:
            del self._segments[segment_id]
            logger.info("Segment deleted", segment_id=segment_id)
            return True
        return False

    def activate_segment(self, segment_id: str) -> Optional[Segment]:
        """Activate a segment.

        Args:
            segment_id: Segment ID to activate

        Returns:
            Updated segment if found, None otherwise
        """
        return self.update_segment(segment_id, {"is_active": True})

    def deactivate_segment(self, segment_id: str) -> Optional[Segment]:
        """Deactivate a segment.

        Args:
            segment_id: Segment ID to deactivate

        Returns:
            Updated segment if found, None otherwise
        """
        return self.update_segment(segment_id, {"is_active": False})

    def get_segment_count(self, segment_id: str) -> int:
        """Get the count of records in a segment.

        Args:
            segment_id: Segment ID

        Returns:
            Count of records in the segment
        """
        segment = self.get_segment(segment_id)
        if not segment:
            return 0

        count_query = f"SELECT COUNT(*) as count FROM ({segment.snowflake_query})"
        result = self.snowflake.execute_query(count_query)
        return result[0].get("count", 0) if result else 0

    def preview_segment(self, segment_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Preview data from a segment.

        Args:
            segment_id: Segment ID
            limit: Number of records to preview

        Returns:
            List of sample records from the segment
        """
        segment = self.get_segment(segment_id)
        if not segment:
            return []

        preview_query = f"{segment.snowflake_query} LIMIT {limit}"
        return self.snowflake.execute_query(preview_query)

    def fetch_segment_profiles(self, segment_id: str, limit: Optional[int] = None):
        """Fetch all profiles from a segment.

        Args:
            segment_id: Segment ID
            limit: Optional limit on number of records

        Yields:
            Batches of customer profiles
        """
        segment = self.get_segment(segment_id)
        if not segment:
            raise ValueError(f"Segment not found: {segment_id}")

        yield from self.snowflake.fetch_segment_data(
            table_name=segment.snowflake_table,
            query=segment.snowflake_query,
            limit=limit,
        )
