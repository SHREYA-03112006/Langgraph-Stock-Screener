from typing import Any, Optional
import json
import yfinance as yf
from langchain.tools import tool


VALID_SCREEN_TYPES = list(yf.PREDEFINED_SCREENER_QUERIES.keys())


def _safe_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_ticker_info(symbol: str, info: dict[str, Any]) -> dict[str, Any]:
    """Normalize Yahoo Finance Ticker.info into a consistent dictionary."""
    price = (
        _safe_float(info.get("currentPrice"))
        or _safe_float(info.get("regularMarketPrice"))
        or _safe_float(info.get("previousClose"))
    )
    return {
        "symbol": (info.get("symbol") or symbol).upper(),
        "companyName": info.get("shortName") or info.get("longName") or symbol.upper(),
        "currentPrice": price,
        "peRatio": _safe_float(info.get("trailingPE")) or _safe_float(info.get("forwardPE")),
        "marketCap": _safe_float(info.get("marketCap")),
        "revenueGrowth": _safe_float(info.get("revenueGrowth")),
        "profitMargins": _safe_float(info.get("profitMargins")),
        "fiftyTwoWeekHigh": _safe_float(info.get("fiftyTwoWeekHigh")),
        "fiftyTwoWeekLow": _safe_float(info.get("fiftyTwoWeekLow")),
        "dividendYield": _safe_float(info.get("dividendYield")),
        "sector": info.get("sector") or "N/A",
        "exchange": info.get("exchange") or "N/A",
        "currency": info.get("currency") or "USD",
    }


def get_stock_details(symbol: str) -> dict[str, Any]:
    """Fetch normalized financial details for a single stock ticker."""
    clean_symbol = (symbol or "").strip().upper()
    if not clean_symbol:
        return {"error": "Stock symbol is required."}

    try:
        ticker = yf.Ticker(clean_symbol)
        info = ticker.info or {}
        if not info or (info.get("regularMarketPrice") is None and info.get("currentPrice") is None and info.get("shortName") is None):
            return {"error": f"No data found for ticker '{clean_symbol}'."}
        return {"stock": _normalize_ticker_info(clean_symbol, info)}
    except Exception as exc:
        return {"error": f"Failed to fetch data for '{clean_symbol}': {exc}"}


def matches_criteria(
    stock: dict[str, Any],
    min_pe: Optional[float] = None,
    max_pe: Optional[float] = None,
    min_market_cap: Optional[float] = None,
    min_revenue_growth: Optional[float] = None,
    min_profit_margin: Optional[float] = None,
) -> bool:
    """Check whether a normalized stock dictionary satisfies all provided filters."""
    pe = stock.get("peRatio")
    if min_pe is not None and (pe is None or pe < min_pe):
        return False
    if max_pe is not None and (pe is None or pe > max_pe):
        return False

    mcap = stock.get("marketCap")
    if min_market_cap is not None and (mcap is None or mcap < min_market_cap):
        return False

    rev_growth = stock.get("revenueGrowth")
    if min_revenue_growth is not None and (rev_growth is None or rev_growth * 100 < min_revenue_growth):
        return False

    margin = stock.get("profitMargins")
    if min_profit_margin is not None and (margin is None or margin * 100 < min_profit_margin):
        return False

    return True


def screen_stocks(
    screen_type: str = "undervalued_growth_stocks",
    offset: int = 0,
    size: int = 12,
    min_pe: Optional[float] = None,
    max_pe: Optional[float] = None,
    min_market_cap: Optional[float] = None,
    min_revenue_growth: Optional[float] = None,
    min_profit_margin: Optional[float] = None,
) -> dict[str, Any]:
    """Screen stocks using Yahoo Finance predefined queries and custom financial filters."""
    if screen_type not in yf.PREDEFINED_SCREENER_QUERIES:
        return {
            "error": f"Invalid screen_type '{screen_type}'. Valid options: {', '.join(VALID_SCREEN_TYPES[:8])}..."
        }

    try:
        query = yf.PREDEFINED_SCREENER_QUERIES[screen_type]["query"]
        result = yf.screen(query, offset=offset, size=size)
        quotes = result.get("quotes", []) if isinstance(result, dict) else []
    except Exception as exc:
        return {"error": f"Yahoo Finance screener error: {exc}", "results": []}

    has_custom_filters = any(
        v is not None for v in (min_pe, max_pe, min_market_cap, min_revenue_growth, min_profit_margin)
    )

    matched: list[dict[str, Any]] = []
    for quote in quotes:
        symbol = quote.get("symbol")
        if not symbol:
            continue

        # Enrich with Ticker.info when custom filters require fields not in yf.screen quotes
        if has_custom_filters:
            details = get_stock_details(symbol)
            if "stock" not in details:
                continue
            stock = details["stock"]
        else:
            stock = {
                "symbol": symbol,
                "companyName": quote.get("shortName") or quote.get("longName") or symbol,
                "currentPrice": _safe_float(quote.get("regularMarketPrice")) or _safe_float(quote.get("bid")),
                "peRatio": _safe_float(quote.get("trailingPE")) or _safe_float(quote.get("forwardPE")),
                "marketCap": _safe_float(quote.get("marketCap")),
                "revenueGrowth": _safe_float(quote.get("revenueGrowth")),
                "profitMargins": _safe_float(quote.get("profitMargins")),
                "fiftyTwoWeekHigh": _safe_float(quote.get("fiftyTwoWeekHigh")),
                "fiftyTwoWeekLow": _safe_float(quote.get("fiftyTwoWeekLow")),
                "dividendYield": _safe_float(quote.get("dividendYield")),
                "sector": quote.get("sector") or "N/A",
                "exchange": quote.get("exchange") or "N/A",
                "currency": quote.get("currency") or "USD",
            }

        if matches_criteria(
            stock,
            min_pe=min_pe,
            max_pe=max_pe,
            min_market_cap=min_market_cap,
            min_revenue_growth=min_revenue_growth,
            min_profit_margin=min_profit_margin,
        ):
            matched.append(stock)

    return {
        "screen_type": screen_type,
        "count": len(matched),
        "results": matched,
    }


def compare_stocks(symbol1: str, symbol2: str) -> dict[str, Any]:
    """Fetch and return financial metrics for two stocks side-by-side."""
    s1 = get_stock_details(symbol1)
    if "error" in s1:
        return {"error": s1["error"]}

    s2 = get_stock_details(symbol2)
    if "error" in s2:
        return {"error": s2["error"]}

    return {
        "stock1": s1["stock"],
        "stock2": s2["stock"],
    }


@tool
def simple_screener(screen_type: str, offset: int = 0) -> str:
    """Returns screened assets (stocks, funds, bonds) given popular criteria.

    Args:
        screen_type: One of a default set of stock screener queries from yahoo finance.
        aggressive_small_caps, day_gainers, day_losers, growth_technology_stocks,
        most_actives, most_shorted_stocks, small_cap_gainers,
        undervalued_growth_stocks, undervalued_large_caps,
        conservative_foreign_funds, high_yield_bond, portfolio_anchors,
        solid_large_growth_funds, solid_midcap_growth_funds, top_mutual_funds.
        offset: the pagination start point.

    Returns:
        A JSON string output of assets that meet the criteria.
    """
    if screen_type not in yf.PREDEFINED_SCREENER_QUERIES:
        return json.dumps({
            "error": f"Invalid screen_type '{screen_type}'.",
            "valid_screen_types": VALID_SCREEN_TYPES,
        })

    try:
        query = yf.PREDEFINED_SCREENER_QUERIES[screen_type]["query"]
        result = yf.screen(query, offset=offset, size=5)
    except Exception as exc:
        return json.dumps({"error": f"Failed to run screener: {exc}"})

    fields = [
        "shortName", "bid", "ask", "regularMarketPrice", "exchange",
        "fiftyTwoWeekHigh", "fiftyTwoWeekLow", "averageAnalystRating",
        "dividendYield", "symbol", "trailingPE", "marketCap",
    ]
    output_data = []
    for stock_detail in result.get("quotes", []):
        details = {key: val for key, val in stock_detail.items() if key in fields}
        output_data.append(details)

    return f"Stock Screener Results: {output_data}"


if __name__ == "__main__":
    print(simple_screener.invoke({"screen_type": "day_gainers", "offset": 0}))
