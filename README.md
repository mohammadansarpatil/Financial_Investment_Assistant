# Financial Investment Assistant

A portfolio recommendation tool that combines **Modern Portfolio Theory-style optimization** with **real-time market data**.

This project includes:
- a **Streamlit UI** for onboarding, risk selection, and portfolio visualization
- a **FastAPI backend** for data fetching, risk metrics (beta/volatility), and optimization

> Built as an MSc project and cleaned up to be **GitHub/recruiter-ready** (docs, CI, sensible `.gitignore`).

---

## What it does

- Lets a user select a **risk level** (low / medium / high) and investment amount
- Fetches market data (via `yfinance`) and computes:
  - returns
  - volatility
  - beta
- Generates an optimized portfolio with practical constraints (e.g., max weight per stock / sector)
- Displays allocation and charts in the UI

---

## Tech Stack

- **Frontend:** Streamlit + Plotly
- **Backend:** FastAPI + Pydantic
- **Data:** Pandas / NumPy / SciPy, live prices via `yfinance`
- **Testing:** Pytest (tests live in `tests/`)
- **CI:** GitHub Actions (`.github/workflows/ci.yml`)

---

## Project Structure

> Django-style naming does not apply here — this is a Streamlit + FastAPI project.

```text
main.py                 Streamlit entry point (routes to onboarding/news/app)
frontend/               Streamlit pages/components
backend/                FastAPI service + optimization logic
data/                   Small sample CSVs + helpers (large artifacts ignored)
docs/                   Architecture + (optional) academic report/presentation
tests/                  Unit tests (pytest)
```

---

## Run Locally

### Prerequisites
- Python 3.10+ recommended

### Setup
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env  # optional
```

### 1) Start the backend (FastAPI)
```bash
cd backend
python main.py
```

Backend runs on:
- http://127.0.0.1:8000

### 2) Start the frontend (Streamlit)
Open a new terminal at repo root:

```bash
source .venv/bin/activate
streamlit run main.py
```

Streamlit runs on:
- http://127.0.0.1:8501

---

## Configuration

The Streamlit app reads the backend URL from an environment variable:

- `BACKEND_API_URL` (default: `http://127.0.0.1:8000`)

Example (macOS/Linux):
```bash
export BACKEND_API_URL="http://127.0.0.1:8000"
```

---

## Tests

```bash
python -m pytest -q
```

---

## Screenshots

Add screenshots to `docs/screenshots/` and link them here.

---

## Notes on Data

- Small CSVs under `data/` are kept to make the repo easy to run.
- Large generated artifacts (e.g., cached parquet files, logs) are intentionally ignored by Git.
  If you want to version data, remove the relevant patterns from `.gitignore`.

---

## License

MIT — see [LICENSE](LICENSE).
