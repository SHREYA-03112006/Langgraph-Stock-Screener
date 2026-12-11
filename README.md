# LangGraph Stock Screener

An AI-powered stock screener built with Python, LangGraph, Yahoo Finance (`yfinance`), Ollama, and a lightweight HTML/CSS/JavaScript frontend served via Python's built-in `http.server`.

## Technology Stack

- **Backend**: Python 3.13+, LangGraph, LangChain
- **Frontend Server**: Python built-in `http.server` (`ThreadingHTTPServer`)
- **Frontend**: HTML, CSS, and vanilla JavaScript
- **Stock Data**: Yahoo Finance (`yfinance`)
- **AI Model**: Ollama (`langchain-ollama`, default `llama3.2`)

## Features

### Implemented Features
- **Quick Stock Search**: Look up real-time stock metrics by ticker symbol (e.g., `AAPL`, `MSFT`).
- **Stock Screener**: Filter stocks using Yahoo Finance predefined presets and custom criteria (Min/Max P/E Ratio, Min Market Cap, Min Revenue Growth %, Min Profit Margin %).
- **Screening Results Table**: View company name, ticker, current price, P/E ratio, market cap, revenue growth, and profit margin.
- **AI Stock Analysis**: Generate factual explanations (why a stock matched, financial strengths, potential risks, and observations) using LangGraph and Ollama, plus a natural-language query box.
- **Stock Comparison**: Compare two stocks side-by-side across key financial metrics.
- **CLI Mode**: Preserve the original interactive terminal workflow (`flow.py`).

### Planned Features
- Pagination controls for screening results.
- Saved watchlists and export to CSV.

## Project Structure

```text
Stock Screener/
├── flow.py               # LangGraph workflow, Ollama integration, and CLI loop
├── tool.py               # Yahoo Finance screener, stock lookup, and comparison helpers
├── server.py             # Python http.server serving static files and JSON API
├── static/
│   ├── index.html        # Minimalist single-page UI
│   ├── styles.css        # Clean light-theme styling
│   └── app.js            # Frontend API integration
├── tests/
│   └── test_screener.py  # Unit tests for screening, validation, and error handling
├── pyproject.toml        # Project dependencies
└── README.md             # Project documentation
```

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/SHREYA-03112006/Langgraph-Stock-Screener.git
   cd Langgraph-Stock-Screener
   ```
2. Install dependencies (using `uv` or `pip`):
   ```bash
   uv sync
   ```
   Or with `pip`:
   ```bash
   pip install -e .
   ```
3. Ensure [Ollama](https://ollama.com/) is installed and running locally, and pull the default model:
   ```bash
   ollama pull llama3.2
   ```

## Environment Configuration

Configure optional environment variables before running:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `OLLAMA_MODEL` | `llama3.2` | Ollama model name used by LangGraph |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `HOST` | `127.0.0.1` | HTTP server bind address |
| `PORT` | `8000` | HTTP server port |

## How to Run

### Web Application
Start the Python HTTP server:
```bash
uv run server.py
```
Then open `http://127.0.0.1:8000` in your browser.

### CLI Mode
Run the original LangGraph terminal loop:
```bash
uv run flow.py
```

### Run Tests
```bash
python -m unittest discover -s tests -v
```

## Example Screening Queries
- *"Find undervalued growth stocks with a P/E ratio under 25"*
- *"Show me today's day gainers"*
- *"Look up financial metrics for NVDA"*
