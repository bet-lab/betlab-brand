"""PoC 스크립트가 쓰는 기준 경로. poc/ 폴더 아래에 fonts/(내려받은 서체)와 site/(만든 페이지)가 생긴다."""
from pathlib import Path
POC = str(Path(__file__).resolve().parents[1]) + "/"
