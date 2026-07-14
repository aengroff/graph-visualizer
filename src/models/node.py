"""Node model - represents graph nodes (data structure only)."""

from typing import Optional, Dict, Any, List
from uuid import UUID

from src.database import Database


class Node:
    """Node model representing a graph node."""
    
    def __init__(
        self,
        id: Optional[UUID] = None,
        graph_id: Optional[UUID] = None,
        label: str = "",
        node_type: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        created_at: Optional[str] = None
    ):
        self.id = id
        self.graph_id = graph_id
        self.label = label
        self.node_type = node_type
        self.metadata = metadata or {}
        self.created_at = created_at
    
    @classmethod
    def create(
        cls,
        graph_id: UUID,
        label: str,
        node_type: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> "Node":
        """Create a new node in the database."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO nodes (graph_id, label, node_type, metadata)
                VALUES (%s, %s, %s, %s)
                RETURNING id, graph_id, label, node_type, metadata, created_at
                """,
                (str(graph_id), label, node_type, Database._to_json(metadata or {}))
            )
            row = cursor.fetchone()
            return cls(**row)
    
    @classmethod
    def get_by_id(cls, node_id: UUID) -> Optional["Node"]:
        """Retrieve a node by ID."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM nodes WHERE id = %s",
                (str(node_id),)
            )
            row = cursor.fetchone()
            return cls(**row) if row else None
    
    @classmethod
    def get_by_graph(cls, graph_id: UUID) -> List["Node"]:
        """Get all nodes for a graph."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM nodes WHERE graph_id = %s ORDER BY created_at",
                (str(graph_id),)
            )
            return [cls(**row) for row in cursor.fetchall()]
    
    def update(
        self,
        label: Optional[str] = None,
        node_type: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Update node properties."""
        if label is not None:
            self.label = label
        if node_type is not None:
            self.node_type = node_type
        if metadata is not None:
            self.metadata = metadata
        
        with Database.get_cursor() as cursor:
            cursor.execute(
                """
                UPDATE nodes
                SET label = %s, node_type = %s, metadata = %s
                WHERE id = %s
                """,
                (self.label, self.node_type, Database._to_json(self.metadata), str(self.id))
            )
    
    def delete(self) -> None:
        """Delete the node (cascades to edges and positions)."""
        with Database.get_cursor() as cursor:
            cursor.execute("DELETE FROM nodes WHERE id = %s", (str(self.id),))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "id": str(self.id),
            "graph_id": str(self.graph_id),
            "label": self.label,
            "node_type": self.node_type,
            "metadata": self.metadata,
            "created_at": self.created_at
        }


# Helper method for Database class
def _to_json(data: Dict[str, Any]) -> str:
    """Convert dict to JSON string for JSONB columns."""
    import json
    return json.dumps(data)

Database._to_json = staticmethod(_to_json)
