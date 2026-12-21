from fastapi import FastAPI

app = FastAPI(title="TopTest")

@app.get("/health")
def health():
    return {"status": "ok"}
