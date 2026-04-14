from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from dotenv import load_dotenv
load_dotenv()
from immerslide_from_scratch.router import router as scratch_router

app = FastAPI(title="Immersium API", version="1.0.0", docs_url="/docs")

app.add_middleware(CORSMiddleware,
    allow_origins=["http://localhost:4200","http://127.0.0.1:4200"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

for f in ["static/images","static/videos","static/audio","static/generated"]:
    os.makedirs(f, exist_ok=True)

app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(scratch_router, prefix="/generate", tags=["Generation"])

@app.get("/")
async def root():
    return {"message":"Immersium API","status":"running","docs":"http://localhost:8000/docs"}

@app.get("/health")
async def health():
    key = os.environ.get("OPENAI_API_KEY","")
    return {"status":"ok","openai_configured":bool(key),"key_preview":key[:8]+"..." if key else "NOT SET"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=7000, reload=True)
