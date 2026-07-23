"""Layout-related API endpoints."""

import traceback
from fastapi import APIRouter, HTTPException
from uuid import UUID

from src.models import Graph, Layout
from src.api.schemas import PositionUpdateRequest

router = APIRouter(prefix="/api", tags=["layouts"])


@router.get("/graph/{graph_id}/layouts")
async def get_layouts(graph_id: str):
    """Get all layouts for a graph."""
    graph_uuid = UUID(graph_id)
    
    try:
        graph = Graph.get_by_id(graph_uuid)
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        layouts = Layout.get_by_graph(graph_uuid)
        return {"layouts": [l.model_dump() for l in layouts]}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/layout/{layout_id}/positions")
async def update_positions(layout_id: str, request: PositionUpdateRequest):
    """Update node positions for a specific layout."""
    layout_uuid = UUID(layout_id)
    
    try:
        # Validate layout exists
        layout = Layout.get_by_id(layout_uuid)
        if not layout:
            raise HTTPException(status_code=404, detail="Layout not found")
        
        # Update positions
        for pos in request.positions:
            try:
                node_uuid = UUID(pos.node_id)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid UUID format for node_id: {pos.node_id}")
            layout.set_node_position(node_uuid, pos.x, pos.y)
        
        return {
            "success": True,
            "message": f"Updated {len(request.positions)} node positions"
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/layout/{layout_id}/edge-settings")
async def get_edge_settings(layout_id: str):
    """Get edge visual settings for a layout."""
    layout_uuid = UUID(layout_id)
    
    try:
        layout = Layout.get_by_id(layout_uuid)
        if not layout:
            raise HTTPException(status_code=404, detail="Layout not found")
        
        settings = layout.get_edge_settings()
        return {"settings": settings}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
