"""Celery application for background task processing."""

from celery import Celery
from src.config.settings import settings

# Create Celery app
celery_app = Celery(
    'cdp',
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=['src.services.sync_service'],
)

# Configure Celery
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max
    worker_prefetch_multiplier=1,
)


@celery_app.task(bind=True, max_retries=3)
def execute_sync_task(self, job_id: str, dry_run: bool = False):
    """Celery task to execute a sync job.

    Args:
        job_id: Sync job ID to execute
        dry_run: If True, don't actually send data
    """
    try:
        from src.services.sync_service import SyncService, SegmentService, DestinationService
        
        segment_service = SegmentService()
        destination_service = DestinationService()
        sync_service = SyncService(segment_service, destination_service)
        
        import asyncio
        result = asyncio.run(sync_service.execute_sync(job_id, dry_run=dry_run))
        
        return {
            "job_id": job_id,
            "status": result.status.value,
            "records_processed": result.records_processed,
            "records_failed": result.records_failed,
        }
        
    except Exception as exc:
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
