"""Try the document search by itself. 
Shows each passage, its source, page and similarity score."""

import sys
from pathlib import Path

from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from tools import retrieval

retrieval.MIN_SCORE = 0.0  
question = " ".join(sys.argv[1:]) or "What is food affordability?"
result = retrieval.search(question)
print("Status:", result["status"])
for passage in result.get("passages", []):
    print(f"\n[{passage['score']}] {passage['source']} p.{passage['page']}\n{passage['text'][:400]}...")
