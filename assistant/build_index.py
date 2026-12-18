from pathlib import Path
from assistant.service import components

if __name__=="__main__":
    index,_,_=components()
    index.build(Path(__file__).resolve().parents[1]/"knowledge")
    print(f"Indexed fictional documents with {index.embedder.name}")
