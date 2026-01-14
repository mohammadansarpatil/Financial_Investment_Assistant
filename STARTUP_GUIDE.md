# Startup Guide (Quick)

For full documentation, see `README.md`.

## Local run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Terminal 1:
```bash
cd backend
python main.py
```

Terminal 2 (repo root):
```bash
streamlit run main.py
```

## Tests
```bash
python -m pytest -q
```
