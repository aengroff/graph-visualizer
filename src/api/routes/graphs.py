"""Graph-related API endpoints."""

import traceback
from fastapi import APIRouter, HTTPException
from uuid import UUID

from src.models import Graph
from src.api.schemas import GraphCreateRequest

router = APIRouter(prefix="/api", tags=["graphs"])


@router.get("/graphs")
async def list_graphs():
    """List all graphs."""
    try:
        graphs = Graph.list_all()
        return {"graphs": [g.model_dump() for g in graphs]}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/graphs", status_code=201)
async def create_graph(request: GraphCreateRequest):
    """Create a new graph with a default layout."""
    try:
        graph = Graph.create(name=request.name)
        return {
            "success": True,
            "graph": graph.model_dump(),
            "message": f"Graph '{graph.name}' created successfully"
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/graph/{graph_id}")
async def get_graph(graph_id: str, layout_id: str = None):
    """
    Get graph data including nodes, edges, and layout positions.
    
    If layout_id is provided, returns positions from that layout.
    Otherwise, returns the first available layout or empty positions.
    """
    from src.models import Node, Edge, Layout
    
    graph_uuid = UUID(graph_id)
    layout_uuid = UUID(layout_id) if layout_id else None
    
    try:
        # Validate and get graph
        graph = Graph.get_by_id(graph_uuid)
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        # Get nodes and edges
        nodes = Node.get_by_graph(graph_uuid)
        edges = Edge.get_by_graph(graph_uuid)
        
        # Get layout and positions
        positions = {}
        layout = None
        
        if layout_uuid:
            layout = Layout.get_by_id(layout_uuid)
            if layout and layout.graph_id == graph.id:
                positions = layout.get_node_positions()
        else:
            # Get first available layout
            layouts = Layout.get_by_graph(graph_uuid)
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
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/graph/{graph_id}")
async def delete_graph(graph_id: str):
    """
    Delete a graph and all associated nodes, edges, and layouts.
    """
    graph_uuid = UUID(graph_id)
    
    try:
        graph = Graph.get_by_id(graph_uuid)
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        graph_label = graph.name
        graph.delete()
        
        return {
            "success": True,
            "message": f"Graph '{graph_label}' deleted successfully"
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
