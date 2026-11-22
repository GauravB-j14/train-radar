"""Endpoints for the bundled simulated train-position replay."""
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query

from app.services.replay_service import REPLAY_DAY, get_replay_positions, get_replay_summary

router = APIRouter(prefix="/replay", tags=["Simulated Train Replay"])


@router.get("/summary")
def replay_summary():
    return get_replay_summary()


@router.get("/positions")
def replay_positions(
    at: datetime = Query(default=datetime.fromisoformat(f"{REPLAY_DAY}T12:00:00")),
    line: str | None = Query(default=None, min_length=2, max_length=2),
):
    selected = at.replace(tzinfo=None)
    if selected.date().isoformat() != REPLAY_DAY:
        raise HTTPException(status_code=400, detail=f"Replay data is available for {REPLAY_DAY} only.")
    if line:
        line = line.upper()
        if line not in {item["code"] for item in get_replay_summary()["lines"]}:
            raise HTTPException(status_code=400, detail="Choose WR, CR, HB, or TH.")
    return get_replay_positions(selected, line)
