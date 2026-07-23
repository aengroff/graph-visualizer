"""FastAPI application for the graph visualizer."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

from src.database import Database, seed_initial_data
from src.api.routes import graphs, nodes, edges, layouts

app = FastAPI(title="Graph Visualizer API")

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(graphs.router)
app.include_router(nodes.router)
app.include_router(edges.router)
app.include_router(layouts.router)

# Mount static files
app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.on_event("startup")
async def startup_event():
    """Initialize database connection pool on startup."""
    Database.initialize()
    
    # Seed initial data if database is empty
    seed_initial_data()


@app.on_event("shutdown")
async def shutdown_event():
    """Close database connections on shutdown."""
    Database.close()


@app.get("/")
async def root():
    """Redirect to the frontend."""
    return RedirectResponse(url="/static/index.html")
