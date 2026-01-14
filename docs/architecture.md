# Architecture Overview

This project is split into two layers:

## 1) Streamlit UI (Frontend)

Entry point: `main.py`

The Streamlit app provides the user-facing experience:
- onboarding / risk selection
- portfolio recommendations and visualization
- market/news views (if enabled)

Streamlit imports UI modules from `frontend/` (for example `frontend/app.py`, `frontend/onboarding.py`).

## 2) FastAPI Service (Backend API)

Entry point: `backend/main.py`

The FastAPI app exposes endpoints for:
- fetching / validating tickers and metadata
- downloading market data (via `yfinance`)
- computing risk metrics (volatility, beta, returns)
- portfolio optimization (Modern Portfolio Theory-style constraints)

Core backend modules:
- `backend/utils.py` – data fetching helpers and caching utilities
- `backend/preprocess.py` – cleaning/alignment/returns calculations
- `backend/analysis.py` – volatility/beta calculations
- `backend/portfolio_optimization.py` – optimizer + constraints
- `backend/rules_engine.py` – rules to classify/select assets

## Data

By default, the app can pull data live using `yfinance`.
Any derived artifacts (processed history, cached downloads, logs) are treated as **runtime outputs** and should not be committed to Git.

See `data/` for small sample CSVs and `data/dummy_data.py` for generating demo data.
