"""Edge CRUD API endpoints."""

import traceback
from fastapi import APIRouter, HTTPException
from uuid import UUID

from src.models import Graph, Node, Edge
from src.api.schemas import EdgeCreateRequest, EdgeUpdateRequest

router = APIRouter(prefix="/api", tags=["edges"])


@router.get("/relationship-types")
async def list_relationship_types():
    """List all unique relationship types."""
    try:
        types = Edge.get_unique_types()
        return {"types": types}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/graphs/{graph_id}/edges")
async def list_graph_edges(graph_id: str):
    """List all edges for a specific graph."""
    graph_uuid = UUID(graph_id)
    
    try:
        # Validate graph exists
        graph = Graph.get_by_id(graph_uuid)
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        edges = Edge.get_by_graph(graph_uuid)
        return {"edges": [e.model_dump() for e in edges]}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/graphs/{graph_id}/edges", status_code=201)
async def create_edge(graph_id: str, request: EdgeCreateRequest):
    """
    Create a new edge between two nodes.
    Validates that both nodes exist and are different.
    """
    graph_uuid = UUID(graph_id)
    source_uuid = UUID(request.source_id)
    target_uuid = UUID(request.target_id)
    
    try:
        # Validate graph exists
        graph = Graph.get_by_id(graph_uuid)
        if not graph:
            raise HTTPException(status_code=404, detail="Graph not found")
        
        # Validate source and target are different
        if source_uuid == target_uuid:
            raise HTTPException(
                status_code=400,
                detail="Source and target nodes must be different"
            )
        
        # Validate source node exists
        source_node = Node.get_by_id(source_uuid)
        if not source_node:
            raise HTTPException(status_code=404, detail="Source node not found")
        
        if source_node.graph_id != graph.id:
            raise HTTPException(
                status_code=400,
                detail="Source node does not belong to this graph"
            )
        
        # Validate target node exists
        target_node = Node.get_by_id(target_uuid)
        if not target_node:
            raise HTTPException(status_code=404, detail="Target node not found")
        
        if target_node.graph_id != graph.id:
            raise HTTPException(
                status_code=400,
                detail="Target node does not belong to this graph"
            )
        
        # Create the edge
        edge = Edge.create(
            graph_id=graph_uuid,
            source_id=source_uuid,
            target_id=target_uuid,
            relationship_type=request.relationship_type,
            metadata=request.metadata
        )
        
        assert edge is not None, "Edge creation failed, returned None"
        return {
            "success": True,
            "edge": edge.model_dump() if edge else None,
            "message": "Edge created successfully"
        }
    except Exception as e:
        # Handle unique constraint violation
        if "unique_edge" in str(e).lower():
            raise HTTPException(
                status_code=409,
                detail="An edge with this relationship already exists between these nodes"
            )
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/edges/{edge_id}")
async def get_edge(edge_id: str):
    """Get details for a single edge."""
    edge_uuid = UUID(edge_id)

    try:
        edge = Edge.get_by_id(edge_uuid)
        if not edge:
            raise HTTPException(status_code=404, detail="Edge not found")
        
        return {"edge": edge.model_dump()}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/edges/{edge_id}")
async def update_edge(edge_id: str, request: EdgeUpdateRequest):
    """Update an existing edge's properties."""
    edge_uuid = UUID(edge_id)

    try:
        edge = Edge.get_by_id(edge_uuid)
        if not edge:
            raise HTTPException(status_code=404, detail="Edge not found")
        
        # Update source/target if provided
        if request.source_id:
            edge.source_id = UUID(request.source_id)
        if request.target_id:
            edge.target_id = UUID(request.target_id)
            
        # Update only provided fields
        edge.update(
            relationship_type=request.relationship_type,
            metadata=request.metadata
        )
        
        # Fetch updated edge
        updated_edge = Edge.get_by_id(edge_uuid)
        
        return {
            "success": True,
            "edge": updated_edge.model_dump() if updated_edge else None,
            "message": "Edge updated successfully"
        }
    except Exception as e:
        # Handle unique constraint violation
        if "unique_edge" in str(e).lower():
            raise HTTPException(
                status_code=409,
                detail="An edge with this relationship already exists between these nodes"
            )
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/edges/{edge_id}")
async def delete_edge(edge_id: str):
    """Delete an edge."""
    edge_uuid = UUID(edge_id)
    
    try:
        edge = Edge.get_by_id(edge_uuid)
        if not edge:
            raise HTTPException(status_code=404, detail="Edge not found")
        
        edge.delete()
        
        return {
            "success": True,
            "message": "Edge deleted successfully"
        }
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
