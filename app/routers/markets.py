
from fastapi import APIRouter, Depends, HTTPException, Query
from app.database import get_db
from app.models.schemas import Market, MarketCreate, ResponseSuccess, ResponseError, MarketStats
from app.models.schemas import User as UserSchema
from app.routers.auth import get_current_user
from app.services.dflow_client import dflow_client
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
def create_market(market: MarketCreate, current_user: UserSchema = Depends(get_current_user)):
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
    # This calls our new client
    data = await dflow_client.get_markets()
    
    # User provided URL: https://pond.dflow.net/prediction-market-metadata-api-reference/markets/markets
    # This implies the response is likely a list or a dict with a list.
    
    items = []
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict) and "markets" in data:
        items = data["markets"]
    
    count = 0
    with get_db() as conn:
        for m in items:
            # Adjust mapping based on real API if known, else generic
            title = m.get("title") or m.get("name", "Unknown Market")
            desc = m.get("description", "")
            # If DFlow gives IDs, we should store them. 
            # For now, simplistic sync.
            
            exists = conn.execute("SELECT id FROM markets WHERE title = ?", [title]).fetchone()
            if not exists:
                conn.execute(
                    """INSERT INTO markets (title, description, category, yes_price, no_price, volume, start_date, end_date, is_verified)
                       VALUES (?, ?, ?, 0.5, 0.5, 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP + INTERVAL 30 DAY, TRUE)""",
                    [title, desc, "DFlow"]
                )
                count += 1
            
    return ResponseSuccess(data={"synced": count, "message": f"Synced {count} markets from DFlow"})
