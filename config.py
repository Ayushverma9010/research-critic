"""Central configuration for the Scientific Mentor."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent
DATABASE_DIR = ROOT / "database"
CHROMA_DIR = DATABASE_DIR / "chroma"
PDF_CACHE_DIR = DATABASE_DIR / "pdfs"
MEMORY_FILE = DATABASE_DIR / "research_memory.json"

CONTACT_EMAIL = os.getenv("CONTACT_EMAIL", "captayushverma@gmail.com")
UNPAYWALL_EMAIL = os.getenv("UNPAYWALL_EMAIL", CONTACT_EMAIL)

TIMEOUT = 20
MAX_PAPERS_FOR_PDF = 8
MAX_CHUNKS_PER_PAPER = 12
CHUNK_SIZE = 900
CHUNK_OVERLAP = 120
TOP_EVIDENCE_CHUNKS = 15

for path in (DATABASE_DIR, CHROMA_DIR, PDF_CACHE_DIR):
    path.mkdir(parents=True, exist_ok=True)
