import json
import unittest
from unittest.mock import patch

from flow import analyze_stock_with_ai, run_agent_query
from tool import matches_criteria, simple_screener


class TestStockScreener(unittest.TestCase):
    def test_matches_criteria_passes_when_within_bounds(self):
        stock = {
            "peRatio": 18.5,
            "marketCap": 50_000_000_000,
            "revenueGrowth": 0.15,
            "profitMargins": 0.22,
        }
        self.assertTrue(
            matches_criteria(
                stock,
                min_pe=10,
                max_pe=25,
                min_market_cap=10_000_000_000,
                min_revenue_growth=10,
                min_profit_margin=15,
            )
        )

    def test_matches_criteria_rejects_missing_data_when_filter_set(self):
        stock = {
            "peRatio": None,
            "marketCap": 50_000_000_000,
            "revenueGrowth": 0.15,
            "profitMargins": 0.22,
        }
        self.assertFalse(matches_criteria(stock, max_pe=25))

    def test_simple_screener_invalid_screen_type(self):
        res = simple_screener.invoke({"screen_type": "not_a_real_screen", "offset": 0})
        data = json.loads(res)
        self.assertIn("error", data)

    def test_run_agent_query_empty_prompt(self):
        res = run_agent_query("   ")
        self.assertIn("error", res)

    def test_analyze_stock_missing_symbol(self):
        res = analyze_stock_with_ai({})
        self.assertIn("error", res)

    @patch("flow.graph.invoke")
    def test_run_agent_query_handles_exception(self, mock_invoke):
        mock_invoke.side_effect = RuntimeError("Ollama offline")
        res = run_agent_query("Find undervalued stocks")
        self.assertIn("error", res)
        self.assertIn("Ollama offline", res["error"])


if __name__ == "__main__":
    unittest.main()
