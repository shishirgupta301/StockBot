# Step 9: Reports router — daily report endpoints
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import DailyReport
from schemas import ReportResponse

router = APIRouter()


@router.get("", response_model=list[ReportResponse])
def list_reports(limit: int = 30, db: Session = Depends(get_db)):
    """Get all daily reports, newest first."""
    reports = (
        db.query(DailyReport)
        .order_by(DailyReport.report_date.desc())
        .limit(limit)
        .all()
    )
    return [
        ReportResponse(
            id=r.id,
            report_date=r.report_date,
            report_data=r.report_data,
            sent_to_telegram=r.sent_to_telegram,
            sent_at=r.sent_at,
            created_at=r.created_at,
        )
        for r in reports
    ]


@router.get("/{date}", response_model=ReportResponse)
def get_report(date: str, db: Session = Depends(get_db)):
    """Get a specific daily report by date (YYYY-MM-DD)."""
    try:
        report_date = datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(400, "Invalid date format. Use YYYY-MM-DD")

    report = (
        db.query(DailyReport)
        .filter(DailyReport.report_date >= report_date)
        .filter(DailyReport.report_date < report_date.replace(hour=23, minute=59))
        .first()
    )
    if not report:
        raise HTTPException(404, f"No report found for {date}")

    return ReportResponse(
        id=report.id,
        report_date=report.report_date,
        report_data=report.report_data,
        sent_to_telegram=report.sent_to_telegram,
        sent_at=report.sent_at,
        created_at=report.created_at,
    )
