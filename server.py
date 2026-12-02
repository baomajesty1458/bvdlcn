"""Chạy Sổ BVDLCN: .venv\\Scripts\\python.exe server.py [--port 8600] [--host 127.0.0.1]"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import uvicorn  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1", help="Chỉ đổi sang 0.0.0.0 sau reverse proxy HTTPS")
    ap.add_argument("--port", type=int, default=8600)
    ap.add_argument("--reload", action="store_true")
    a = ap.parse_args()
    uvicorn.run("bvdlcn.api:app", host=a.host, port=a.port, reload=a.reload, app_dir=str(ROOT / "src"))
