"""Node model - represents graph nodes (data structure only)."""

import json  # Added standard library import
from datetime import datetime  # Added standard library import
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from uuid import UUID

from src.database import Database


class Node(BaseModel):
    """Node model representing a graph node."""
    id: Optional[UUID] = None
    graph_id: Optional[UUID] = None
    label: str = ""
    node_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None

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
                # Fixed Line 44: Using standard json.dumps directly
                (str(graph_id), label, node_type, json.dumps(metadata or {}))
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
                (self.label, self.node_type, json.dumps(self.metadata), str(self.id))
            )
    
    def delete(self) -> None:
        """Delete the node (cascades to edges and positions)."""
        with Database.get_cursor() as cursor:
            cursor.execute("DELETE FROM nodes WHERE id = %s", (str(self.id),))
   