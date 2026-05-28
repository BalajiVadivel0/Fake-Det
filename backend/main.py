from fastapi import FastAPI

app = FastAPI(title="Fake Video Detection API")

@app.get("/")
def read_root():
    return {"status": "ok", "message": "Forensic Video Analysis API is running."}
