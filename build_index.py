from dotenv import load_dotenv

load_dotenv()

from tools.retrieval import build_index, document_files

print("Documents found:", [p.name for p in document_files()])
print("Chunks indexed:", build_index())
