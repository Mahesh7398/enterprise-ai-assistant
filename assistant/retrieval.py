"""Persistent tiny vector store. Default hashing is lexical; Ollama enables embeddings."""
import hashlib, json, math, re, sqlite3
from contextlib import closing
from pathlib import Path

class HashEmbedder:
    name="hash-v1-256"
    def embed(self,text):
        v=[0.0]*256
        for token in re.findall(r"[a-z0-9]+",text.lower()):
            i=int.from_bytes(hashlib.sha256(token.encode()).digest()[:4],"big")%len(v)
            v[i]+=1
        return v

def cosine(a,b):
    if len(a)!=len(b):
        raise ValueError("Embedding dimensions differ; rebuild index")
    dot=sum(x*y for x,y in zip(a,b))
    norm=math.sqrt(sum(x*x for x in a)*sum(y*y for y in b))
    return dot/norm if norm else 0.0

class Index:
    def __init__(self,path,embedder):
        self.path=Path(path)
        self.embedder=embedder
    def build(self,folder):
        # Input documents are tiny, explicit files; no network or confidential data.
        rows=[]
        for doc in sorted(Path(folder).glob("*.md")):
            text=doc.read_text(encoding="utf-8").strip()
            for i in range(0,len(text),800):
                chunk=text[i:i+800]
                rows.append((f"{doc.name}#{i//800+1}",chunk,json.dumps(self.embedder.embed(chunk))))
        if not rows:
            raise ValueError("No knowledge documents")
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS chunks(id TEXT PRIMARY KEY, text TEXT, vector TEXT)")
            db.execute("CREATE TABLE IF NOT EXISTS metadata(model TEXT)")
            db.execute("DELETE FROM chunks")
            db.execute("DELETE FROM metadata")
            db.executemany("INSERT INTO chunks VALUES(?,?,?)",rows)
            db.execute("INSERT INTO metadata VALUES(?)",(self.embedder.name,))
    def search(self,question,k=2,threshold=.12):
        vec=self.embedder.embed(question)
        with closing(sqlite3.connect(self.path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            if db.execute("SELECT model FROM metadata").fetchone()[0]!=self.embedder.name:
                raise ValueError("Embedding model changed; rebuild index")
            hits=[{"source":i,"text":t,"score":cosine(vec,json.loads(v))}
                  for i,t,v in db.execute("SELECT * FROM chunks")]
        ranked = sorted(
            (h for h in hits if h["score"] >= threshold),
            key=lambda h: (-h["score"], h["source"])
        )

        if not ranked:
            return []

        relative_cutoff = ranked[0]["score"] * 0.82

        return [
            h for h in ranked
            if h["score"] >= relative_cutoff
        ][:k]
