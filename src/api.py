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


class NodeCreateRequest(BaseModel):
    label: str
    node_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class NodeUpdateRequest(BaseModel):
    label: Optional[str] = None
    node_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class EdgeCreateRequest(BaseModel):
    source_id: str
    target_id: str
    relationship_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class EdgeUpdateRequest(BaseModel):
    relationship_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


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
        return {"graphs": [g.model_dump() for g in graphs]}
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
            "graph": graph.model_dump(),
            "nodes": [n.model_dump() for n in nodes],
            "edges": [e.model_dump() for e in edges],
            "layout": layout.model_dump() if layout else None,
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
        return {"layouts": [l.model_dump() for l in layouts]}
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


# Node CRUD Endpoints

@app.post("/api/graphs/{graph_id}/nodes", status_code=201)
async def create_node(graph_id: str, request: NodeCreateRequest):
    """
    Create a new node in a graph.
    Automatically adds default position to all existing layouts.
    """
    try:
        # Validate graph exists
        graph = Graph.get_by_id(UUID(graph_id))
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        # Create the node
        node = Node.create(
            graph_id=UUID(graph_id),
            label=request.label,
            node_type=request.node_type,
            metadata=request.metadata
        )
        
        # Add default position to all layouts for this graph
        layouts = Layout.get_by_graph(UUID(graph_id))
        for layout in layouts:
            # Default position at (100, 100) - frontend will handle repositioning
            assert node.id is not None, "Node ID should not be None after creation"
            layout.set_node_position(node.id, x=100.0, y=100.0)
        
        return {
            "success": True,
            "node": node.model_dump(),
            "message": f"Node created and added to {len(layouts)} layout(s)"
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/nodes/{node_id}")
async def get_node(node_id: str):
    """Get details for a single node."""
    try:
        node = Node.get_by_id(UUID(node_id))
        if not node:
            raise HTTPException(status_code=404, detail="Node not found")
        
        return {"node": node.model_dump()}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/nodes/{node_id}")
async def update_node(node_id: str, request: NodeUpdateRequest):
    """Update an existing node's properties."""
    try:
        node = Node.get_by_id(UUID(node_id))
        if not node:
            raise HTTPException(status_code=404, detail="Node not found")
        
        # Update only provided fields
        node.update(
            label=request.label,
            node_type=request.node_type,
            metadata=request.metadata
        )
        
        # Fetch updated node
        updated_node = Node.get_by_id(UUID(node_id))
        
        assert updated_node is not None, "Updated node should not be None"
        return {
            "success": True,
            "node": updated_node.model_dump(),
            "message": "Node updated successfully"
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/nodes/{node_id}")
async def delete_node(node_id: str):
    """
    Delete a node.
    Cascades to delete associated edges and positions automatically.
    """
    try:
        node = Node.get_by_id(UUID(node_id))
        if not node:
            raise HTTPException(status_code=404, detail="Node not found")
        
        node_label = node.label
        node.delete()
        
        return {
            "success": True,
            "message": f"Node '{node_label}' deleted successfully"
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Edge CRUD Endpoints

@app.post("/api/graphs/{graph_id}/edges", status_code=201)
async def create_edge(graph_id: str, request: EdgeCreateRequest):
    """
    Create a new edge between two nodes.
    Validates that both nodes exist and are different.
    """
    try:
        # Validate graph exists
        graph = Graph.get_by_id(UUID(graph_id))
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        # Validate source and target are different
        if request.source_id == request.target_id:
            raise HTTPException(
                status_code=400,
                detail="Source and target nodes must be different"
            )
        
        # Validate source node exists
        source_node = Node.get_by_id(UUID(request.source_id))
        if not source_node:
            raise HTTPException(status_code=404, detail="Source node not found")
        
        if source_node.graph_id != graph.id:
            raise HTTPException(
                status_code=400,
                detail="Source node does not belong to this graph"
            )
        
        # Validate target node exists
        target_node = Node.get_by_id(UUID(request.target_id))
        if not target_node:
            raise HTTPException(status_code=404, detail="Target node not found")
        
        if target_node.graph_id != graph.id:
            raise HTTPException(
                status_code=400,
                detail="Target node does not belong to this graph"
            )
        
        # Create the edge
        edge = Edge.create(
            graph_id=UUID(graph_id),
            source_id=UUID(request.source_id),
            target_id=UUID(request.target_id),
            relationship_type=request.relationship_type,
            metadata=request.metadata
        )
        
        assert edge is not None, "Edge creation failed, returned None"
        return {
            "success": True,
            "edge": edge.model_dump() if edge else None,
            "message": "Edge created successfully"
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        # Handle unique constraint violation
        if "unique_edge" in str(e).lower():
            raise HTTPException(
                status_code=409,
                detail="An edge with this relationship already exists between these nodes"
            )
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/edges/{edge_id}")
async def get_edge(edge_id: str):
    """Get details for a single edge."""
    try:
        edge = Edge.get_by_id(UUID(edge_id))
        if not edge:
            raise HTTPException(status_code=404, detail="Edge not found")
        
        return {"edge": edge.model_dump()}
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/edges/{edge_id}")
async def update_edge(edge_id: str, request: EdgeUpdateRequest):
    """Update an existing edge's properties."""
    try:
        edge = Edge.get_by_id(UUID(edge_id))
        if not edge:
            raise HTTPException(status_code=404, detail="Edge not found")
        
        # Update only provided fields
        edge.update(
            relationship_type=request.relationship_type,
            metadata=request.metadata
        )
        
        # Fetch updated edge
        updated_edge = Edge.get_by_id(UUID(edge_id))
        
        return {
            "success": True,
            "edge": updated_edge.model_dump() if updated_edge else None,
            "message": "Edge updated successfully"
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        # Handle unique constraint violation
        if "unique_edge" in str(e).lower():
            raise HTTPException(
                status_code=409,
                detail="An edge with this relationship already exists between these nodes"
            )
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/edges/{edge_id}")
async def delete_edge(edge_id: str):
    """Delete an edge."""
    try:
        edge = Edge.get_by_id(UUID(edge_id))
        if not edge:
            raise HTTPException(status_code=404, detail="Edge not found")
        
        edge.delete()
        
        return {
            "success": True,
            "message": "Edge deleted successfully"
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
async def root():
    """Redirect to the frontend."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/static/index.html")
