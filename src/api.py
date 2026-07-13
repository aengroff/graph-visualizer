"""FastAPI application for the graph visualizer."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from uuid import UUID

from src.models import Graph, Node, Edge, Layout
from src.database import Database

app = FastAPI(title="Graph Visualizer API")

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="frontend"), name="static")


# Pydantic models for request/response
class NodePositionUpdate(BaseModel):
    node_id: str
    x: float
    y: float


class PositionUpdateRequest(BaseModel):
    positions: List[NodePositionUpdate]


@app.on_event("startup")
async def startup_event():
    """Initialize database connection pool on startup."""
    Database.initialize()
    
    # Seed initial data if database is empty
    from src.database import seed_initial_data
    seed_initial_data()


@app.on_event("shutdown")
async def shutdown_event():
    """Close database connections on shutdown."""
    Database.close()


@app.get("/api/graphs")
async def list_graphs():
    """List all graphs."""
    try:
        graphs = Graph.list_all()
        return {"graphs": [g.to_dict() for g in graphs]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/graph/{graph_id}")
async def get_graph(graph_id: str, layout_id: Optional[str] = None):
    """
    Get graph data including nodes, edges, and layout positions.
    
    If layout_id is provided, returns positions from that layout.
    Otherwise, returns the first available layout or empty positions.
    """
    try:
        # Validate and get graph
        graph = Graph.get_by_id(UUID(graph_id))
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        # Get nodes and edges
        nodes = Node.get_by_graph(UUID(graph_id))
        edges = Edge.get_by_graph(UUID(graph_id))
        
        # Get layout and positions
        positions = {}
        layout = None
        
        if layout_id:
            layout = Layout.get_by_id(UUID(layout_id))
            if layout and layout.graph_id == graph.id:
                positions = layout.get_node_positions()
        else:
            # Get first available layout
            layouts = Layout.get_by_graph(UUID(graph_id))
            if layouts:
                layout = layouts[0]
                positions = layout.get_node_positions()
        
        return {
            "graph": graph.to_dict(),
            "nodes": [n.to_dict() for n in nodes],
            "edges": [e.to_dict() for e in edges],
            "layout": layout.to_dict() if layout else None,
            "positions": positions
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/layout/{layout_id}/positions")
async def update_positions(layout_id: str, request: PositionUpdateRequest):
    """Update node positions for a specific layout."""
    try:
        # Validate layout exists
        layout = Layout.get_by_id(UUID(layout_id))
        if not layout:
            raise HTTPException(status_code=404, detail="Layout not found")
        
        # Update positions
        for pos in request.positions:
            layout.set_node_position(UUID(pos.node_id), pos.x, pos.y)
        
        return {
            "success": True,
            "message": f"Updated {len(request.positions)} node positions"
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/graph/{graph_id}/layouts")
async def get_layouts(graph_id: str):
    """Get all layouts for a graph."""
    try:
        graph = Graph.get_by_id(UUID(graph_id))
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        layouts = Layout.get_by_graph(UUID(graph_id))
        return {"layouts": [l.to_dict() for l in layouts]}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/layout/{layout_id}/edge-settings")
async def get_edge_settings(layout_id: str):
    """Get edge visual settings for a layout."""
    try:
        layout = Layout.get_by_id(UUID(layout_id))
        if not layout:
            raise HTTPException(status_code=404, detail="Layout not found")
        
        settings = layout.get_edge_settings()
        return {"settings": settings}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """Redirect to the frontend."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/static/index.html")
