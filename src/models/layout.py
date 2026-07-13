"""Layout model - represents visual configurations separate from graph data."""

from typing import Optional, Dict, Any, List, Tuple
from uuid import UUID

from src.database import Database


class Layout:
    """Layout model representing visual configuration for a graph."""
    
    def __init__(
        self,
        id: Optional[UUID] = None,
        graph_id: Optional[UUID] = None,
        name: str = "",
        description: Optional[str] = None,
        created_at: Optional[str] = None,
        updated_at: Optional[str] = None
    ):
        self.id = id
        self.graph_id = graph_id
        self.name = name
        self.description = description
        self.created_at = created_at
        self.updated_at = updated_at
    
    @classmethod
    def create(
        cls,
        graph_id: UUID,
        name: str,
        description: Optional[str] = None
    ) -> "Layout":
        """Create a new layout for a graph."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO layouts (graph_id, name, description)
                VALUES (%s, %s, %s)
                RETURNING id, graph_id, name, description, created_at, updated_at
                """,
                (str(graph_id), name, description)
            )
            row = cursor.fetchone()
            return cls(**row)
    
    @classmethod
    def get_by_id(cls, layout_id: UUID) -> Optional["Layout"]:
        """Retrieve a layout by ID."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM layouts WHERE id = %s",
                (str(layout_id),)
            )
            row = cursor.fetchone()
            return cls(**row) if row else None
    
    @classmethod
    def get_by_graph(cls, graph_id: UUID) -> List["Layout"]:
        """Get all layouts for a graph."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM layouts WHERE graph_id = %s ORDER BY created_at",
                (str(graph_id),)
            )
            return [cls(**row) for row in cursor.fetchall()]
    
    def set_node_position(self, node_id: UUID, x: float, y: float) -> None:
        """Set the position of a node in this layout."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO node_positions (layout_id, node_id, x, y)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (layout_id, node_id)
                DO UPDATE SET x = EXCLUDED.x, y = EXCLUDED.y
                """,
                (str(self.id), str(node_id), x, y)
            )
    
    def get_node_positions(self) -> Dict[str, Tuple[float, float]]:
        """Get all node positions for this layout."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                "SELECT node_id, x, y FROM node_positions WHERE layout_id = %s",
                (str(self.id),)
            )
            return {str(row['node_id']): (row['x'], row['y']) for row in cursor.fetchall()}
    
    def set_edge_settings(
        self,
        relationship_type: str,
        settings: Dict[str, Any]
    ) -> None:
        """Set default visual settings for an edge relationship type."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO default_edge_settings (layout_id, relationship_type, settings)
                VALUES (%s, %s, %s)
                ON CONFLICT (layout_id, relationship_type)
                DO UPDATE SET settings = EXCLUDED.settings
                """,
                (str(self.id), relationship_type, Database._to_json(settings))
            )
    
    def get_edge_settings(self) -> Dict[str, Dict[str, Any]]:
        """Get all edge settings for this layout."""
        with Database.get_cursor() as cursor:
            cursor.execute(
                "SELECT relationship_type, settings FROM default_edge_settings WHERE layout_id = %s",
                (str(self.id),)
            )
            return {row['relationship_type']: row['settings'] for row in cursor.fetchall()}
    
    def delete(self) -> None:
        """Delete the layout (cascades to positions and settings)."""
        with Database.get_cursor() as cursor:
            cursor.execute("DELETE FROM layouts WHERE id = %s", (str(self.id),))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "id": str(self.id),
            "graph_id": str(self.graph_id),
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
