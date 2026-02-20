from typing import Any, Dict, List, Optional


class BaseRepository:
    """Base repository with common helpers for row-to-dict conversion."""

    @staticmethod
    def _row_to_dict(columns: List[str], row: Any) -> Optional[Dict[str, Any]]:
        if row is None:
            return None
        return dict(zip(columns, row))

    @staticmethod
    def _rows_to_dicts(columns: List[str], rows: List[Any]) -> List[Dict[str, Any]]:
        return [dict(zip(columns, row)) for row in rows]
