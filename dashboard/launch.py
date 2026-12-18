"""Launch the AfyaPlus observability dashboard from the dashboard/ folder.

The FastAPI app itself lives in the project root (../dashboard.py); this launcher
adds the root to sys.path and switches the working directory to the root so the
drift/cost/evaluation CSVs resolve correctly.

Run from the capstone-week3 directory:  python dashboard/launch.py
Then open http://127.0.0.1:8000  (Prometheus scrape: /metrics)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import dashboard as dash  # noqa: E402
import uvicorn  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(dash.app, host="127.0.0.1", port=8000)