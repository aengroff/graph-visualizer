"""Node CRUD API endpoints."""

import traceback
from fastapi import APIRouter, HTTPException
from uuid import UUID

from src.models import Graph, Node, Layout
from src.api.schemas import NodeCreateRequest, NodeUpdateRequest

router = APIRouter(prefix="/api", tags=["nodes"])


@router.post("/graphs/{graph_id}/nodes", status_code=201)
async def create_node(graph_id: str, request: NodeCreateRequest):
    """
    Create a new node in a graph.
    Automatically adds default position to all existing layouts.
    """
    graph_uuid = UUID(graph_id)
    
    try:
        # Validate graph exists
        graph = Graph.get_by_id(graph_uuid)
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        # Create the node
        node = Node.create(
            graph_id=graph_uuid,
            label=request.label,
            node_type=request.node_type,
            metadata=request.metadata
        )
        
        # Add default position to all layouts for this graph
        layouts = Layout.get_by_graph(graph_uuid)
        for layout in layouts:
            # Default position at (100, 100) - frontend will handle repositioning
            assert node.id is not None, "Node ID should not be None after creation"
            layout.set_node_position(node.id, x=100.0, y=100.0)
        
        return {
            "success": True,
            "node": node.model_dump(),
            "message": f"Node created and added to {len(layouts)} layout(s)"
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/nodes/{node_id}")
async def get_node(node_id: str):
    """Get details for a single node."""
    node_uuid = UUID(node_id)
    
    try:
        node = Node.get_by_id(node_uuid)
        if not node:
            raise HTTPException(status_code=404, detail="Node not found")
        
        return {"node": node.model_dump()}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/nodes/{node_id}")
async def update_node(node_id: str, request: NodeUpdateRequest):
    """Update an existing node's properties."""
    node_uuid = UUID(node_id)
    
    try:
        node = Node.get_by_id(node_uuid)
        if not node:
            raise HTTPException(status_code=404, detail="Node not found")
        
        # Update only provided fields
        node.update(
            label=request.label,
            node_type=request.node_type,
            metadata=request.metadata
        )
        
        # Fetch updated node
        updated_node = Node.get_by_id(node_uuid)
        
        assert updated_node is not None, "Updated node should not be None"
        return {
            "success": True,
            "node": updated_node.model_dump(),
            "message": "Node updated successfully"
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/nodes/{node_id}")
async def delete_node(node_id: str):
    """
    Delete a node.
    Cascades to delete associated edges and positions automatically.
    """
    node_uuid = UUID(node_id)
    
    try:
        node = Node.get_by_id(node_uuid)
        if not node:
            raise HTTPException(status_code=404, detail="Node not found")
        
        node_label = node.label
        node.delete()
        
        return {
            "success": True,
            "message": f"Node '{node_label}' deleted successfully"
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
