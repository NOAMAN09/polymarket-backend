
from fastapi import APIRouter, Depends, HTTPException, Query
from app.database import get_db
from app.models.schemas import Market, MarketCreate, ResponseSuccess, ResponseError, MarketStats
from app.routers.auth import get_current_user, User
from app.services.dflow_service import dflow_service
from typing import List, Optional
from datetime import datetime, timedelta

router = APIRouter()

@router.get("/", response_model=ResponseSuccess)
def list_markets(
    page: int = 1, 
    limit: int = 20, 
    category: Optional[str] = None,
    search: Optional[str] = None
):
    offset = (page - 1) * limit
    query = "SELECT * FROM markets"
    params = []
    
    filters = []
    if category:
        filters.append("category = ?")
        params.append(category)
    if search:
        filters.append("title ILIKE ?")
        params.append(f"%{search}%")
        
    if filters:
        query += " WHERE " + " AND ".join(filters)
        
    query += " LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()
        
        # Mapping
        columns = ['id', 'title', 'description', 'category', 'yes_price', 'no_price', 'volume', 
                   'liquidity', 'start_date', 'end_date', 'is_verified', 'is_resolved', 
                   'resolution_outcome', 'creator_id']
        markets = [dict(zip(columns, row)) for row in rows]
        
        return ResponseSuccess(data={"items": markets, "page": page, "limit": limit})

@router.post("/", response_model=ResponseSuccess)
def create_market(market: MarketCreate, current_user: User = Depends(get_current_user)):
    with get_db() as conn:

        row = conn.execute(
            """INSERT INTO markets (title, description, category, start_date, end_date, creator_id)
               VALUES (?, ?, ?, ?, ?, ?) RETURNING id""",
            [market.title, market.description, market.category, market.start_date, market.end_date, current_user.id]
        ).fetchone()
        id = row[0]
        return ResponseSuccess(data={"id": id, "message": "Market created"})

@router.get("/{id}", response_model=ResponseSuccess)
def get_market(id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM markets WHERE id = ?", [id]).fetchone()
        if not row:
             raise HTTPException(status_code=404, detail="Market not found")
        
        columns = ['id', 'title', 'description', 'category', 'yes_price', 'no_price', 'volume', 
                   'liquidity', 'start_date', 'end_date', 'is_verified', 'is_resolved', 
                   'resolution_outcome', 'creator_id']
        return ResponseSuccess(data=dict(zip(columns, row)))

@router.post("/sync-dflow", response_model=ResponseSuccess)
async def sync_from_dflow(limit: int = 10):
    """Fetch markets from DFlow and insert into local DB."""
    data = await dflow_service.get_markets(limit=limit)
    
    contacts = []
    if isinstance(data, dict) and "markets" in data:
        items = data["markets"]
    elif isinstance(data, list):
        items = data
    else:
        items = []

    count = 0
    with get_db() as conn:
        for m in items:
            # Basic mapping
            title = m.get("title", "Unknown Market")
            desc = m.get("subtitle", "")
            volume = float(m.get("volume", 0))
            
            # Times are likely unix timestamps (seconds)
            start_ts = datetime.fromtimestamp(m.get("openTime", 0)) if m.get("openTime") else datetime.now()
            end_ts = datetime.fromtimestamp(m.get("closeTime", 0)) if m.get("closeTime") else datetime.now() + timedelta(days=30)
            
            # Check if exists (by title close enough or store ticker? I don't have ticker col. skipping dedup for now/MVP)
            # Better: Check unique title or use DFlow ID if I added it. I didn't. 
            # I will just insert for now or check title.
            exists = conn.execute("SELECT id FROM markets WHERE title = ?", [title]).fetchone()
            if not exists:
                conn.execute(
                    """INSERT INTO markets (title, description, category, yes_price, no_price, volume, start_date, end_date, is_verified)
                       VALUES (?, ?, ?, 0.5, 0.5, ?, ?, ?, TRUE)""",
                    [title, desc, "DFlow", volume, start_ts, end_ts]
                )
                count += 1
            
    return ResponseSuccess(data={"synced": count, "message": f"Synced {count} markets from DFlow"})
