from fastapi import APIRouter, Depends, HTTPException

from app.auth.deps import DB, get_current_user
from app.loss import service
from app.loss.schemas import SegmentLossDetail

router = APIRouter(prefix="/api/loss", dependencies=[Depends(get_current_user)])


@router.get("/segments/{segment_id}")
def segment(db: DB, segment_id: int) -> SegmentLossDetail:
    rows = service.segment_rows(db, segment_id)
    if not rows:
        raise HTTPException(404, "Segment not found")
    return SegmentLossDetail(**rows[0], history=service.history(db, segment_id),
                          cores=service.core_losses(db, segment_id, rows[0]["calculated_db"]))

