from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models import User
from app.services.dashboard_service import compute_dashboard_metrics

router = APIRouter(prefix="/dashboard", tags=["Career Intelligence Dashboard"])


@router.get("/metrics")
def get_dashboard_metrics(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return compute_dashboard_metrics(db, current_user)
