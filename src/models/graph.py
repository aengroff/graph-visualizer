"""Graph model - represents the container for nodes and edges."""

from typing import Optional, Dict, Any, List
from uuid import UUID
from datetime import datetime

from src.database import Database


class Graph:
    """Graph model representing a graph container."""
    
    def __init__(
        self,
        id: Optional[UUID] = None,
        name: str = "",
        description: Optional[str] = None,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None
    ):
        self.id = id
        self.name = name
        self.description = description
        self.created_at = created_at
        self.updated_at = updated_at
    
    @classmethod
    def create(cls, name: str, description: Optional[str] = None) -> "Graph":
        """Create a new graph in the database."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO graphs (name, description)
                VALUES (%s, %s)
                RETURNING id, name, description, created_at, updated_at
                """,
                (name, description)
            )
            row = cursor.fetchone()
            return cls(**row)
    
    @classmethod
    def get_by_id(cls, graph_id: UUID) -> Optional["Graph"]:
        """Retrieve a graph by ID."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM graphs WHERE id = %s",
                (str(graph_id),)
            )
            row = cursor.fetchone()
            return cls(**row) if row else None
    
    @classmethod
    def list_all(cls) -> List["Graph"]:
        """List all graphs."""
        with Database.get_cursor() as cursor:
            cursor.execute("SELECT * FROM graphs ORDER BY created_at DESC")
            return [cls(**row) for row in cursor.fetchall()]
    
    def update(self, name: Optional[str] = None, description: Optional[str] = None) -> None:
        """Update graph properties."""
        if name is not None:
            self.name = name
        if description is not None:
            self.description = description
        
        with Database.get_cursor() as cursor:
            cursor.execute(
                """
                UPDATE graphs
                SET name = %s, description = %s
                WHERE id = %s
                RETURNING updated_at
                """,
                (self.name, self.description, str(self.id))
            )
            row = cursor.fetchone()
            self.updated_at = row['updated_at']
    
    def delete(self) -> None:
        """Delete the graph (cascades to nodes, edges, layouts)."""
        with Database.get_cursor() as cursor:
            cursor.execute("DELETE FROM graphs WHERE id = %s", (str(self.id),))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "id": str(self.id),
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
