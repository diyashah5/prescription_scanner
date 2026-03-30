import uvicorn
import os
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware

# Import the FastAPI app from app_new
from app_new import app

if __name__ == "__main__":
    # Create necessary directories
    os.makedirs("uploads", exist_ok=True)
    
    # Start the server
    uvicorn.run(
        "app_new:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        workers=1
    )
