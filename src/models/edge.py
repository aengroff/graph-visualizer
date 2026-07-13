"""Edge model - represents graph edges/relationships (data structure only)."""

from typing import Optional, Dict, Any, List
from uuid import UUID

from src.database import Database


class Edge:
    """Edge model representing a graph relationship."""
    
    def __init__(
        self,
        id: Optional[UUID] = None,
        graph_id: Optional[UUID] = None,
        source_id: Optional[UUID] = None,
        target_id: Optional[UUID] = None,
        relationship_type: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        created_at: Optional[str] = None
    ):
        self.id = id
        self.graph_id = graph_id
        self.source_id = source_id
        self.target_id = target_id
        self.relationship_type = relationship_type
        self.metadata = metadata or {}
        self.created_at = created_at
    
    @classmethod
    def create(
        cls,
        graph_id: UUID,
        source_id: UUID,
        target_id: UUID,
        relationship_type: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> "Edge":
        """Create a new edge in the database."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO edges (graph_id, source_id, target_id, relationship_type, metadata)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id, graph_id, source_id, target_id, relationship_type, metadata, created_at
                """,
                (
                    str(graph_id),
                    str(source_id),
                    str(target_id),
                    relationship_type,
                    Database._to_json(metadata or {})
                )
            )
            row = cursor.fetchone()
            return cls(**row)
    
    @classmethod
    def get_by_id(cls, edge_id: UUID) -> Optional["Edge"]:
        """Retrieve an edge by ID."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM edges WHERE id = %s",
                (str(edge_id),)
            )
            row = cursor.fetchone()
            return cls(**row) if row else None
    
    @classmethod
    def get_by_graph(cls, graph_id: UUID) -> List["Edge"]:
        """Get all edges for a graph."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM edges WHERE graph_id = %s ORDER BY created_at",
                (str(graph_id),)
            )
            return [cls(**row) for row in cursor.fetchall()]
    
    def update(
        self,
        relationship_type: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Update edge properties."""
        if relationship_type is not None:
            self.relationship_type = relationship_type
        if metadata is not None:
            self.metadata = metadata
        
        with Database.get_cursor() as cursor:
            cursor.execute(
                """
                UPDATE edges
                SET relationship_type = %s, metadata = %s
                WHERE id = %s
                """,
                (self.relationship_type, Database._to_json(self.metadata), str(self.id))
            )
    
    def delete(self) -> None:
        """Delete the edge."""
        with Database.get_cursor() as cursor:
            cursor.execute("DELETE FROM edges WHERE id = %s", (str(self.id),))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "id": str(self.id),
            "graph_id": str(self.graph_id),
            "source_id": str(self.source_id),
            "target_id": str(self.target_id),
            "relationship_type": self.relationship_type,
            "metadata": self.metadata,
            "created_at": self.created_at
        }
