"""Sync service for synchronizing data to destinations."""

from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
import asyncio
import structlog
import time

from src.models.schemas import SyncJob, SyncStatus, SyncResult, Segment, Destination
from src.services.segment_service import SegmentService
from src.services.destination_service import DestinationService
from src.connectors import BaseConnector

logger = structlog.get_logger(__name__)


class SyncService:
    """Service for synchronizing customer data to destinations."""

    def __init__(
        self,
        segment_service: SegmentService,
        destination_service: DestinationService,
    ):
        """Initialize sync service.

        Args:
            segment_service: Segment service instance
            destination_service: Destination service instance
        """
        self.segment_service = segment_service
        self.destination_service = destination_service
        self._sync_jobs: Dict[str, SyncJob] = {}  # In-memory storage (replace with DB in production)

    def create_sync_job(self, segment_id: str, destination_id: str, dry_run: bool = False) -> SyncJob:
        """Create a new sync job.

        Args:
            segment_id: ID of the segment to sync
            destination_id: ID of the destination to sync to
            dry_run: If True, don't actually send data

        Returns:
            Created sync job
        """
        # Validate segment exists
        segment = self.segment_service.get_segment(segment_id)
        if not segment:
            raise ValueError(f"Segment not found: {segment_id}")

        # Validate destination exists
        destination = self.destination_service.get_destination(destination_id)
        if not destination:
            raise ValueError(f"Destination not found: {destination_id}")

        job = SyncJob(
            id=str(uuid.uuid4()),
            segment_id=segment_id,
            destination_id=destination_id,
            status=SyncStatus.PENDING,
            created_at=datetime.utcnow(),
        )

        self._sync_jobs[job.id] = job
        logger.info("Sync job created", job_id=job.id, segment_id=segment_id, destination_id=destination_id)
        return job

    def get_sync_job(self, job_id: str) -> Optional[SyncJob]:
        """Get a sync job by ID.

        Args:
            job_id: Sync job ID

        Returns:
            Sync job if found, None otherwise
        """
        return self._sync_jobs.get(job_id)

    def list_sync_jobs(self, segment_id: Optional[str] = None, limit: int = 50) -> List[SyncJob]:
        """List sync jobs.

        Args:
            segment_id: Optional filter by segment ID
            limit: Maximum number of jobs to return

        Returns:
            List of sync jobs
        """
        jobs = list(self._sync_jobs.values())
        
        if segment_id:
            jobs = [j for j in jobs if j.segment_id == segment_id]
        
        # Sort by created_at descending and limit
        jobs.sort(key=lambda x: x.created_at or datetime.min, reverse=True)
        return jobs[:limit]

    async def execute_sync(self, job_id: str, dry_run: bool = False) -> SyncResult:
        """Execute a sync job.

        Args:
            job_id: Sync job ID to execute
            dry_run: If True, don't actually send data

        Returns:
            Sync result with statistics
        """
        job = self.get_sync_job(job_id)
        if not job:
            raise ValueError(f"Sync job not found: {job_id}")

        # Update job status
        job.status = SyncStatus.RUNNING
        job.started_at = datetime.utcnow()

        start_time = time.time()
        records_processed = 0
        records_failed = 0
        errors = []

        try:
            # Get connector
            connector = self.destination_service.get_connector_instance(job.destination_id)
            if not connector:
                raise ValueError("Failed to get connector instance")

            # Fetch profiles from segment and sync
            async for batch in self._fetch_and_sync_batch(job.segment_id, connector, dry_run):
                records_processed += batch.get("success_count", 0)
                records_failed += batch.get("failed_count", 0)
                if batch.get("errors"):
                    errors.extend(batch["errors"])

                # Update job progress
                job.records_processed = records_processed
                job.records_failed = records_failed

            job.status = SyncStatus.COMPLETED
            logger.info("Sync job completed", job_id=job_id, processed=records_processed, failed=records_failed)

        except Exception as e:
            job.status = SyncStatus.FAILED
            job.error_message = str(e)
            errors.append(str(e))
            logger.error("Sync job failed", job_id=job_id, error=str(e))

        job.completed_at = datetime.utcnow()
        duration = time.time() - start_time

        return SyncResult(
            job_id=job_id,
            status=job.status,
            records_processed=records_processed,
            records_failed=records_failed,
            errors=errors if errors else None,
            duration_seconds=duration,
        )

    async def _fetch_and_sync_batch(
        self,
        segment_id: str,
        connector: BaseConnector,
        dry_run: bool = False,
    ):
        """Fetch profiles from segment and sync to destination in batches.

        Args:
            segment_id: Segment ID to fetch from
            connector: Connector instance to use
            dry_run: If True, don't actually send data

        Yields:
            Batch results
        """
        try:
            for batch in self.segment_service.fetch_segment_profiles(segment_id):
                if dry_run:
                    logger.info("Dry run - skipping send", batch_size=len(batch))
                    yield {"success_count": len(batch), "failed_count": 0, "errors": []}
                    continue

                # Transform profiles for the connector
                transformed = [connector.transform_profile(profile) for profile in batch]
                
                # Send batch
                result = await connector.bulk_send(transformed)
                yield result

        except Exception as e:
            logger.error("Error fetching and syncing batch", error=str(e))
            raise

    def cancel_sync_job(self, job_id: str) -> bool:
        """Cancel a sync job.

        Args:
            job_id: Sync job ID to cancel

        Returns:
            True if cancelled, False if not found or already completed
        """
        job = self.get_sync_job(job_id)
        if not job:
            return False

        if job.status in [SyncStatus.COMPLETED, SyncStatus.FAILED, SyncStatus.CANCELLED]:
            return False

        job.status = SyncStatus.CANCELLED
        job.completed_at = datetime.utcnow()
        logger.info("Sync job cancelled", job_id=job_id)
        return True

    def get_sync_stats(self, segment_id: Optional[str] = None) -> Dict[str, Any]:
        """Get sync statistics.

        Args:
            segment_id: Optional filter by segment ID

        Returns:
            Dictionary with sync statistics
        """
        jobs = self.list_sync_jobs(segment_id=segment_id, limit=1000)
        
        total_jobs = len(jobs)
        completed_jobs = len([j for j in jobs if j.status == SyncStatus.COMPLETED])
        failed_jobs = len([j for j in jobs if j.status == SyncStatus.FAILED])
        total_records = sum(j.records_processed for j in jobs)
        total_failed = sum(j.records_failed for j in jobs)

        return {
            "total_jobs": total_jobs,
            "completed_jobs": completed_jobs,
            "failed_jobs": failed_jobs,
            "pending_jobs": len([j for j in jobs if j.status == SyncStatus.PENDING]),
            "running_jobs": len([j for j in jobs if j.status == SyncStatus.RUNNING]),
            "total_records_processed": total_records,
            "total_records_failed": total_failed,
            "success_rate": (completed_jobs / total_jobs * 100) if total_jobs > 0 else 0,
        }
