"""API routes for CDP application."""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List, Optional
import structlog

from src.models.schemas import (
    Segment,
    Destination,
    SyncRequest,
    SyncResult,
    SyncJob,
    DestinationType,
)
from src.services.segment_service import SegmentService
from src.services.destination_service import DestinationService
from src.services.sync_service import SyncService
from src.connectors.snowflake import SnowflakeConnector

logger = structlog.get_logger(__name__)

# Initialize services
snowflake_connector = SnowflakeConnector()
segment_service = SegmentService(snowflake_connector)
destination_service = DestinationService()
sync_service = SyncService(segment_service, destination_service)

# Create routers
segments_router = APIRouter(prefix="/segments", tags=["Segments"])
destinations_router = APIRouter(prefix="/destinations", tags=["Destinations"])
sync_router = APIRouter(prefix="/sync", tags=["Sync"])


# Segment routes
@segments_router.post("", response_model=Segment)
async def create_segment(segment: Segment):
    """Create a new customer segment."""
    try:
        return segment_service.create_segment(segment)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@segments_router.get("", response_model=List[Segment])
async def list_segments(active_only: bool = True):
    """List all segments."""
    return segment_service.list_segments(active_only=active_only)


@segments_router.get("/{segment_id}", response_model=Segment)
async def get_segment(segment_id: str):
    """Get a segment by ID."""
    segment = segment_service.get_segment(segment_id)
    if not segment:
        raise HTTPException(status_code=404, detail="Segment not found")
    return segment


@segments_router.put("/{segment_id}", response_model=Segment)
async def update_segment(segment_id: str, updates: dict):
    """Update a segment."""
    segment = segment_service.update_segment(segment_id, updates)
    if not segment:
        raise HTTPException(status_code=404, detail="Segment not found")
    return segment


@segments_router.delete("/{segment_id}")
async def delete_segment(segment_id: str):
    """Delete a segment."""
    if not segment_service.delete_segment(segment_id):
        raise HTTPException(status_code=404, detail="Segment not found")
    return {"message": "Segment deleted"}


@segments_router.get("/{segment_id}/count")
async def get_segment_count(segment_id: str):
    """Get the count of records in a segment."""
    count = segment_service.get_segment_count(segment_id)
    return {"segment_id": segment_id, "count": count}


@segments_router.get("/{segment_id}/preview")
async def preview_segment(segment_id: str, limit: int = 10):
    """Preview data from a segment."""
    try:
        data = segment_service.preview_segment(segment_id, limit=limit)
        return {"segment_id": segment_id, "data": data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Destination routes
@destinations_router.post("", response_model=Destination)
async def create_destination(destination: Destination):
    """Create a new destination connector."""
    try:
        return destination_service.create_destination(destination)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@destinations_router.get("", response_model=List[Destination])
async def list_destinations(
    active_only: bool = True,
    destination_type: Optional[str] = None,
):
    """List all destinations."""
    return destination_service.list_destinations(
        active_only=active_only,
        destination_type=destination_type,
    )


@destinations_router.get("/{destination_id}", response_model=Destination)
async def get_destination(destination_id: str):
    """Get a destination by ID."""
    destination = destination_service.get_destination(destination_id)
    if not destination:
        raise HTTPException(status_code=404, detail="Destination not found")
    return destination


@destinations_router.put("/{destination_id}", response_model=Destination)
async def update_destination(destination_id: str, updates: dict):
    """Update a destination."""
    destination = destination_service.update_destination(destination_id, updates)
    if not destination:
        raise HTTPException(status_code=404, detail="Destination not found")
    return destination


@destinations_router.delete("/{destination_id}")
async def delete_destination(destination_id: str):
    """Delete a destination."""
    if not destination_service.delete_destination(destination_id):
        raise HTTPException(status_code=404, detail="Destination not found")
    return {"message": "Destination deleted"}


@destinations_router.post("/{destination_id}/test")
async def test_destination(destination_id: str):
    """Test a destination connection."""
    result = destination_service.test_destination(destination_id)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result.get("error", "Test failed"))
    return result


# Sync routes
@sync_router.post("", response_model=dict)
async def create_sync_job(request: SyncRequest, background_tasks: BackgroundTasks):
    """Create and queue a sync job."""
    try:
        job = sync_service.create_sync_job(
            segment_id=request.segment_id,
            destination_id=request.destination_id,
            dry_run=request.dry_run,
        )
        
        # Queue the sync job to run in the background
        background_tasks.add_task(run_sync_job, job.id, request.dry_run)
        
        return {"job_id": job.id, "status": job.status.value}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@sync_router.get("/{job_id}", response_model=SyncJob)
async def get_sync_job(job_id: str):
    """Get a sync job by ID."""
    job = sync_service.get_sync_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Sync job not found")
    return job


@sync_router.get("", response_model=List[SyncJob])
async def list_sync_jobs(segment_id: Optional[str] = None, limit: int = 50):
    """List sync jobs."""
    return sync_service.list_sync_jobs(segment_id=segment_id, limit=limit)


@sync_router.post("/{job_id}/cancel")
async def cancel_sync_job(job_id: str):
    """Cancel a sync job."""
    if not sync_service.cancel_sync_job(job_id):
        raise HTTPException(status_code=400, detail="Cannot cancel job")
    return {"message": "Sync job cancelled"}


@sync_router.get("/stats")
async def get_sync_stats(segment_id: Optional[str] = None):
    """Get sync statistics."""
    return sync_service.get_sync_stats(segment_id=segment_id)


async def run_sync_job(job_id: str, dry_run: bool = False):
    """Run a sync job in the background."""
    try:
        result = await sync_service.execute_sync(job_id, dry_run=dry_run)
        logger.info("Sync job completed", job_id=job_id, result=result)
    except Exception as e:
        logger.error("Sync job failed", job_id=job_id, error=str(e))
