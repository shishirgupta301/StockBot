import logging
from fastapi import APIRouter, Query
import yfinance as yf

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("")
def search_stocks(q: str = Query(..., min_length=1), max: int = Query(10, ge=1, le=25)):
    """Search for Indian stocks by name or ticker symbol (NSE/BSE only)."""
    try:
        results = yf.Search(q, max_results=max * 3)
        indian = []
        seen = set()
        for quote in results.quotes:
            symbol = quote.get("symbol", "")
            if symbol in seen:
                continue
            exchange = quote.get("exchDisp", "")
            is_indian = symbol.endswith((".NS", ".BO")) or exchange in ("NSE", "BSE")
            if not is_indian:
                continue
            seen.add(symbol)
            name = quote.get("shortname") or quote.get("longname", "")
            if not name:
                name = symbol.replace(".NS", "").replace(".BO", "")
            indian.append({
                "symbol": symbol,
                "name": name,
                "exchange": "NSE" if symbol.endswith(".NS") or exchange == "NSE" else "BSE",
            })
            if len(indian) >= max:
                break
        return indian
    except Exception as e:
        logger.error(f"Stock search failed for query '{q}': {e}")
        return []
