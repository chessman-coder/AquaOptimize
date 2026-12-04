
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.optimization_routes import router as optimization_router
from routes.evaluation_routes import router as evaluation_router

app = FastAPI(
    title="AquaOptimize API",
    description="Water Distribution Optimization and Evaluation",
    version="1.0.0"
)

# Allow requests from the React development server.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Welcome to AquaOptimize API"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


app.include_router(optimization_router)
app.include_router(evaluation_router)
