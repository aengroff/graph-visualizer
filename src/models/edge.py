"""Edge model - represents graph edges/relationships (data structure only)."""

import json  # Added standard library import
import datetime  # Added standard library import
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from uuid import UUID

from src.database import Database


class Edge(BaseModel):
    """Edge model representing a graph relationship."""
    id: Optional[UUID] = None
    graph_id: Optional[UUID] = None
    source_id: Optional[UUID] = None
    target_id: Optional[UUID] = None
    relationship_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime.datetime] = None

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
                    json.dumps(metadata or {})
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
                SET source_id = %s, target_id = %s, relationship_type = %s, metadata = %s
                WHERE id = %s
                """,
                (str(self.source_id), str(self.target_id), self.relationship_type, json.dumps(self.metadata), str(self.id))
            )
    
    def delete(self) -> None:
        """Delete the edge."""
        with Database.get_cursor() as cursor:
            cursor.execute("DELETE FROM edges WHERE id = %s", (str(self.id),))

    @classmethod
    def get_unique_types(cls) -> List[str]:
        """Get all unique relationship types from the database."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                "SELECT DISTINCT relationship_type FROM edges WHERE relationship_type IS NOT NULL ORDER BY relationship_type"
            )
            return [row["relationship_type"] for row in cursor.fetchall()]
