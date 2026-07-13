"""Database connection and utilities."""

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import SimpleConnectionPool
from contextlib import contextmanager
from typing import Generator, Optional

from src.config import get_config


class Database:
    """Database connection manager with connection pooling."""
    
    _pool: Optional[SimpleConnectionPool] = None
    
    @classmethod
    def initialize(cls, minconn: int = 1, maxconn: int = 10) -> None:
        """Initialize the connection pool."""
        config = get_config()
        cls._pool = SimpleConnectionPool(
            minconn,
            maxconn,
            host=config.DB_HOST,
            port=config.DB_PORT,
            database=config.DB_NAME,
            user=config.DB_USER,
            password=config.DB_PASSWORD
        )
    
    @classmethod
    def close(cls) -> None:
        """Close all connections in the pool."""
        if cls._pool:
            cls._pool.closeall()
            cls._pool = None
    
    @classmethod
    @contextmanager
    def get_connection(cls) -> Generator:
        """Get a connection from the pool (context manager)."""
        if cls._pool is None:
            cls.initialize()
        
        conn = cls._pool.getconn()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cls._pool.putconn(conn)
    
    @classmethod
    @contextmanager
    def get_cursor(cls, cursor_factory=RealDictCursor) -> Generator:
        """Get a cursor from a pooled connection (context manager)."""
        with cls.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=cursor_factory)
            try:
                yield cursor
            finally:
                cursor.close()


def execute_schema(schema_file: str = "database/schema.sql") -> None:
    """Execute the schema SQL file to set up the database."""
    with open(schema_file, 'r') as f:
        schema_sql = f.read()
    
    with Database.get_cursor() as cursor:
        cursor.execute(schema_sql)
    
    print(f"Schema from {schema_file} executed successfully.")


def seed_initial_data() -> None:
    """
    Seed the database with initial data if empty (idempotent).
    Creates a sample graph with nodes, edges, layout, and visual settings.
    """
    from src.models import Graph, Node, Edge, Layout
    
    # Check if any graphs exist
    graphs = Graph.list_all()
    if len(graphs) > 0:
        print("Database already contains data. Skipping seed.")
        return
    
    print("Seeding initial data...")
    
    # Create the default graph
    graph = Graph.create(
        name="Development Canvas",
        description="Sample microservices architecture"
    )
    print(f"Created graph: {graph.name}")
    
    # Create nodes
    nodes_data = [
        {"label": "Core API", "node_type": "service", "metadata": {"language": "Python", "port": 8000}},
        {"label": "Auth Microservice", "node_type": "service", "metadata": {"language": "Go", "port": 8001}},
        {"label": "Postgres Cache", "node_type": "database", "metadata": {"type": "PostgreSQL", "version": "15"}},
        {"label": "Frontend UI", "node_type": "client", "metadata": {"framework": "React", "port": 3000}},
        {"label": "Redis Queue", "node_type": "database", "metadata": {"type": "Redis", "version": "7"}},
        {"label": "Analytics Service", "node_type": "service", "metadata": {"language": "Python", "port": 8002}},
    ]
    
    nodes = {}
    for node_data in nodes_data:
        node = Node.create(
            graph_id=graph.id,
            label=node_data["label"],
            node_type=node_data["node_type"],
            metadata=node_data["metadata"]
        )
        nodes[node_data["label"]] = node
        print(f"  Created node: {node.label}")
    
    # Create edges with different relationship types
    edges_data = [
        {
            "source": "Frontend UI",
            "target": "Core API",
            "type": "depends_on",
            "metadata": {"strength": "high", "protocol": "REST"}
        },
        {
            "source": "Core API",
            "target": "Auth Microservice",
            "type": "depends_on",
            "metadata": {"strength": "high", "protocol": "gRPC"}
        },
        {
            "source": "Core API",
            "target": "Postgres Cache",
            "type": "queries",
            "metadata": {"frequency": "high", "read_write": "both"}
        },
        {
            "source": "Auth Microservice",
            "target": "Postgres Cache",
            "type": "queries",
            "metadata": {"frequency": "medium", "read_write": "read"}
        },
        {
            "source": "Frontend UI",
            "target": "Analytics Service",
            "type": "renders",
            "metadata": {"component": "dashboard"}
        },
        {
            "source": "Core API",
            "target": "Redis Queue",
            "type": "queries",
            "metadata": {"frequency": "high", "read_write": "both"}
        },
        {
            "source": "Analytics Service",
            "target": "Postgres Cache",
            "type": "queries",
            "metadata": {"frequency": "low", "read_write": "read"}
        },
    ]
    
    for edge_data in edges_data:
        edge = Edge.create(
            graph_id=graph.id,
            source_id=nodes[edge_data["source"]].id,
            target_id=nodes[edge_data["target"]].id,
            relationship_type=edge_data["type"],
            metadata=edge_data["metadata"]
        )
        print(f"  Created edge: {edge_data['source']} --[{edge_data['type']}]--> {edge_data['target']}")
    
    # Create default layout
    layout = Layout.create(
        graph_id=graph.id,
        name="Default Layout",
        description="Initial force-directed layout"
    )
    print(f"Created layout: {layout.name}")
    
    # Set initial node positions (arranged in a circle for better initial view)
    import math
    center_x, center_y = 400, 300
    radius = 200
    node_list = list(nodes.values())
    
    for i, node in enumerate(node_list):
        angle = (2 * math.pi * i) / len(node_list)
        x = center_x + radius * math.cos(angle)
        y = center_y + radius * math.sin(angle)
        layout.set_node_position(node.id, x, y)
        print(f"  Set position for {node.label}: ({x:.1f}, {y:.1f})")
    
    # Set visual settings for different edge types
    edge_settings = {
        "depends_on": {
            "color": "#e74c3c",
            "width": 3,
            "style": "solid",
            "description": "Strong dependency"
        },
        "queries": {
            "color": "#3498db",
            "width": 2,
            "style": "dashed",
            "description": "Data query relationship"
        },
        "renders": {
            "color": "#2ecc71",
            "width": 2,
            "style": "solid",
            "description": "UI rendering relationship"
        }
    }
    
    for rel_type, settings in edge_settings.items():
        layout.set_edge_settings(rel_type, settings)
        print(f"  Set edge settings for '{rel_type}': {settings['color']}, {settings['style']}")
    
    print("Initial data seeded successfully!")
