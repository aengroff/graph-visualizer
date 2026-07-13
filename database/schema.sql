-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Graphs table (parent container)
CREATE TABLE graphs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Nodes table (graph data structure)
CREATE TABLE nodes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    graph_id UUID NOT NULL REFERENCES graphs(id) ON DELETE CASCADE,
    label VARCHAR(255) NOT NULL,
    node_type VARCHAR(100),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_graph FOREIGN KEY (graph_id) REFERENCES graphs(id)
);

CREATE INDEX idx_nodes_graph_id ON nodes(graph_id);
CREATE INDEX idx_nodes_type ON nodes(node_type);
CREATE INDEX idx_nodes_metadata ON nodes USING GIN(metadata);

-- Edges table (graph relationships)
CREATE TABLE edges (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    graph_id UUID NOT NULL REFERENCES graphs(id) ON DELETE CASCADE,
    source_id UUID NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    target_id UUID NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    relationship_type VARCHAR(100),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_graph FOREIGN KEY (graph_id) REFERENCES graphs(id),
    CONSTRAINT fk_source FOREIGN KEY (source_id) REFERENCES nodes(id),
    CONSTRAINT fk_target FOREIGN KEY (target_id) REFERENCES nodes(id),
    CONSTRAINT unique_edge UNIQUE (graph_id, source_id, target_id, relationship_type)
);

CREATE INDEX idx_edges_graph_id ON edges(graph_id);
CREATE INDEX idx_edges_source_id ON edges(source_id);
CREATE INDEX idx_edges_target_id ON edges(target_id);
CREATE INDEX idx_edges_relationship_type ON edges(relationship_type);
CREATE INDEX idx_edges_metadata ON edges USING GIN(metadata);

-- Layouts table (visual configuration containers)
CREATE TABLE layouts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    graph_id UUID NOT NULL REFERENCES graphs(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_graph FOREIGN KEY (graph_id) REFERENCES graphs(id),
    CONSTRAINT unique_layout_name UNIQUE (graph_id, name)
);

CREATE INDEX idx_layouts_graph_id ON layouts(graph_id);

-- Node positions table (visual coordinates per layout)
CREATE TABLE node_positions (
    layout_id UUID NOT NULL REFERENCES layouts(id) ON DELETE CASCADE,
    node_id UUID NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    x FLOAT NOT NULL,
    y FLOAT NOT NULL,
    PRIMARY KEY (layout_id, node_id),
    CONSTRAINT fk_layout FOREIGN KEY (layout_id) REFERENCES layouts(id),
    CONSTRAINT fk_node FOREIGN KEY (node_id) REFERENCES nodes(id)
);

CREATE INDEX idx_node_positions_layout_id ON node_positions(layout_id);
CREATE INDEX idx_node_positions_node_id ON node_positions(node_id);

-- Default edge settings table (visual styling per relationship type per layout)
CREATE TABLE default_edge_settings (
    layout_id UUID NOT NULL REFERENCES layouts(id) ON DELETE CASCADE,
    relationship_type VARCHAR(100) NOT NULL,
    settings JSONB NOT NULL DEFAULT '{}',
    PRIMARY KEY (layout_id, relationship_type),
    CONSTRAINT fk_layout FOREIGN KEY (layout_id) REFERENCES layouts(id)
);

CREATE INDEX idx_default_edge_settings_layout_id ON default_edge_settings(layout_id);
CREATE INDEX idx_default_edge_settings_settings ON default_edge_settings USING GIN(settings);

-- Trigger to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_graphs_updated_at BEFORE UPDATE ON graphs
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_layouts_updated_at BEFORE UPDATE ON layouts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
