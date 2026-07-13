# Graph Visualizer Backend

A modular backend for an interactive graph visualizer with strict separation between graph data structure and visual layout configurations.

## Architecture

### Core Design Principle
**Strict Decoupling**: Graph data (nodes/edges) is completely separate from visual configurations (layouts/positions/styling).

### Database Schema

- **graphs**: Container for graph instances
- **nodes**: Graph nodes with labels, types, and metadata
- **edges**: Graph relationships with unique constraint on (graph_id, source_id, target_id, relationship_type)
- **layouts**: Visual configuration containers (multiple layouts per graph)
- **node_positions**: Node coordinates per layout
- **default_edge_settings**: Visual styling per relationship type per layout

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up PostgreSQL database:
```bash
createdb graph_visualizer
```

3. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your database credentials
```

4. Initialize the database schema:
```bash
python -c "from src.database import execute_schema; execute_schema()"
```

## Project Structure

```
.
├── database/
│   └── schema.sql          # PostgreSQL schema definition
├── src/
│   ├── config.py           # Configuration management
│   ├── database.py         # Database connection utilities
│   └── models/
│       ├── __init__.py
│       ├── graph.py        # Graph model
│       ├── node.py         # Node model
│       ├── edge.py         # Edge model
│       └── layout.py       # Layout model
├── requirements.txt
├── .env.example
└── README.md
```

## Usage Example

```python
from src.models import Graph, Node, Edge, Layout

# Create a graph
graph = Graph.create(name="My Graph", description="Example graph")

# Add nodes
node1 = Node.create(graph.id, label="Node 1", node_type="person")
node2 = Node.create(graph.id, label="Node 2", node_type="person")

# Add edge
edge = Edge.create(
    graph.id,
    source_id=node1.id,
    target_id=node2.id,
    relationship_type="knows"
)

# Create a layout
layout = Layout.create(graph.id, name="Default Layout")

# Set node positions
layout.set_node_position(node1.id, x=100.0, y=200.0)
layout.set_node_position(node2.id, x=300.0, y=200.0)

# Set edge styling
layout.set_edge_settings("knows", {"color": "#3498db", "width": 2})
```

## Next Steps

- Add REST API layer (Flask/FastAPI)
- Implement frontend visualization
- Add graph algorithms (layout algorithms, pathfinding, etc.)
- Add authentication and authorization
