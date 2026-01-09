# YouTube Comment Topic & Toxicity Explorer

A full-stack MVP that ingests a YouTube video URL, fetches comments, clusters them into discussion topics, scores toxicity with a self-hosted model, and serves an interactive dashboard to explore the results.

## Tech Stack
- Backend: FastAPI, httpx, SQLAlchemy, sentence-transformers, transformers, scikit-learn
- Frontend: React + Vite, Recharts for visualization, Axios for API calls

## Project Structure
- `backend/app/` — FastAPI service, ingestion, NLP pipeline, and caching logic.
- `frontend/` — Vite React single-page app for input and visualizations.
- `backend/requirements.txt` — Python dependencies.

## Backend Setup
1) From the project root create and activate a virtual environment in backend:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
```
2) Install dependencies:
```bash
pip install -r requirements.txt
```
3) Provide required environment variables (export in your shell):
```bash
export APP_YOUTUBE_API_KEY=YOUR_API_KEY          # required
export APP_DATABASE_URL=sqlite:///./data/app.db  # optional; default points to backend/data/app.db
export APP_MAX_COMMENTS=5000                     # optional; cap on top-level comments
```
4) Ensure the SQLite path exists:
```bash
mkdir -p data
```
5) Run the API:
```bash
uvicorn app.main:app --reload --port 8000
```
The first run will download the embedding/toxicity models from HuggingFace. Keep network enabled until downloads finish.

### API Endpoints
- `GET /health` — Service heartbeat.
- `POST /analyze` — Body: `{"youtube_url": "<full URL>", "force_refresh": false}`. Returns video metadata, topics, toxicity distribution, and per-comment annotations.

### Caching
Results are cached in SQLite keyed by `videoId`. Freshness is controlled by `APP_CACHE_TTL_MINUTES` (default 1440).

## Frontend Setup
1) From the project root install dependencies for the frontend (requires Node.js/npm):
```bash
cd frontend
npm install
```
2) Run dev server (optional: set API URL if not using default localhost:8000):
```bash
VITE_API_URL=http://localhost:8000 npm run dev -- --host
```
If you keep the default API URL, you can run:
```bash
npm run dev -- --host
```
Open the printed URL (default http://localhost:5173); the UI will call the backend at `VITE_API_URL`.

## Notes & Limitations
- You must supply a YouTube Data API key for real ingestion.
- The toxicity model is approximate and may be biased; scores should be treated as directional.
- Maximum comments per video are capped via `APP_MAX_COMMENTS` (default 5000) to keep latency reasonable.
- Topic labels are generated via TF-IDF keywords per cluster.
