// Graph Visualizer - D3.js Application
// Strict separation: graph data vs. visual layout

console.log("🚀 app.js loaded successfully!");

class GraphVisualizer {
    constructor() {
        console.log("🛠️ GraphVisualizer class instantiating...");
        this.svg = null;
        this.simulation = null;
        this.nodes = [];
        this.edges = [];
        this.positions = {};
        this.currentGraph = null;
        this.currentLayout = null;
        this.activeRelationshipTypes = new Set();
        this.allRelationshipTypes = [];
        this.rootNodeId = null;
        this.reachableNodes = new Set();
        
        this.width = 0;
        this.height = 0;
        
        this.init();
    }
    
    init() {
        console.log("⚙️ Starting GraphVisualizer.init()...");
        // Set up SVG
        const container = d3.select('#graph-container');
        this.width = container.node().clientWidth;
        this.height = container.node().clientHeight;
        
        this.svg = container.append('svg')
            .attr('width', this.width)
            .attr('height', this.height);
        
        // Create groups for links and nodes (links first so nodes appear on top)
        this.linkGroup = this.svg.append('g').attr('class', 'links');
        this.nodeGroup = this.svg.append('g').attr('class', 'nodes');
        
        // Set up D3 force simulation
        this.simulation = d3.forceSimulation()
            .force('link', d3.forceLink().id(d => d.id).distance(100))
            .force('charge', d3.forceManyBody().strength(-300))
            .force('center', d3.forceCenter(this.width / 2, this.height / 2))
            .force('collision', d3.forceCollide().radius(40));
        
        // Set up event listeners
        this.setupEventListeners();
        
        // Load graphs
        this.loadGraphs();
    }
    
    setupEventListeners() {
        // Graph selection
        d3.select('#graph-select').on('change', (event) => {
            const graphId = event.target.value;
            if (graphId) {
                this.loadGraph(graphId);
            }
        });
        
        // Layout selection
        d3.select('#layout-select').on('change', (event) => {
            const layoutId = event.target.value;
            if (layoutId && this.currentGraph) {
                this.loadGraph(this.currentGraph, layoutId);
            }
        });
        
        // Create graph button
        console.log("👉 Registering click handler for #create-graph-btn");
        d3.select('#create-graph-btn').on('click', () => {
            console.log("🎯 #create-graph-btn clicked!");
            this.createGraph();
        });
        
        // Save layout button
        d3.select('#save-layout-btn').on('click', () => {
            this.saveLayout();
        });
        
        // Reset button
        d3.select('#reset-btn').on('click', () => {
            this.resetPositions();
        });
        
        // Filter panel toggle
        d3.select('#filter-header').on('click', () => {
            this.toggleFilterPanel();
        });
        
        // Select/Deselect all buttons
        d3.select('#select-all-btn').on('click', () => {
            this.selectAllRelationshipTypes();
        });
        
        d3.select('#deselect-all-btn').on('click', () => {
            this.deselectAllRelationshipTypes();
        });
        
        // Root node selection
        d3.select('#root-node-select').on('change', (event) => {
            const nodeId = event.target.value;
            this.setRootNode(nodeId || null);
        });
        
        d3.select('#clear-root-btn').on('click', () => {
            this.clearRootNode();
        });
        
        // Window resize
        window.addEventListener('resize', () => {
            this.handleResize();
        });
    }
    
    async loadGraphs(selectGraphId = null) {
        try {
            const response = await fetch('/api/graphs');
            const data = await response.json();
            
            const select = d3.select('#graph-select');
            select.selectAll('option:not(:first-child)').remove();
            
            data.graphs.forEach(graph => {
                select.append('option')
                    .attr('value', graph.id)
                    .text(graph.name);
            });
            
            // Auto-select specified graph, or first graph if available
            if (selectGraphId) {
                select.property('value', selectGraphId);
                this.loadGraph(selectGraphId);
            } else if (data.graphs.length > 0) {
                select.property('value', data.graphs[0].id);
                this.loadGraph(data.graphs[0].id);
            }
        } catch (error) {
            this.showStatus('Error loading graphs: ' + error.message, 'error');
        }
    }
    
    async loadGraph(graphId, layoutId = null) {
        try {
            console.log('📥 Loading graph:', graphId, 'with layout:', layoutId);
            
            // Clear existing visualization
            this.clearVisualization();
            
            const url = layoutId 
                ? `/api/graph/${graphId}?layout_id=${layoutId}`
                : `/api/graph/${graphId}`;
            
            const response = await fetch(url);
            const data = await response.json();
            
            console.log('📦 Received graph data:', {
                nodes: data.nodes.length,
                edges: data.edges.length,
                layout: data.layout?.id
            });
            
            this.currentGraph = graphId;
            this.currentLayout = data.layout ? data.layout.id : null;
            this.nodes = data.nodes;
            this.edges = data.edges;
            this.positions = data.positions || {};
            this.edgeSettings = {};
            
            // Extract and initialize relationship types AFTER edges are loaded
            console.log('🔧 About to extract relationship types from', this.edges.length, 'edges');
            this.extractRelationshipTypes();
            this.renderRelationshipFilters();
            
            // Populate root node selector
            this.populateRootNodeSelector();
            
            // Clear root node filter when loading new graph
            this.clearRootNode();
            
            // Load edge settings if layout exists
            if (this.currentLayout) {
                await this.loadEdgeSettings(this.currentLayout);
            }
            
            // Load layouts for this graph
            await this.loadLayouts(graphId);
            
            // Render the graph
            this.render();
            
            // Enable controls
            d3.select('#save-layout-btn').property('disabled', !this.currentLayout);
            d3.select('#reset-btn').property('disabled', false);
            
            this.showStatus(`Loaded graph: ${data.graph.name}`, 'success');
        } catch (error) {
            this.showStatus('Error loading graph: ' + error.message, 'error');
        }
    }
    
    async loadEdgeSettings(layoutId) {
        try {
            const response = await fetch(`/api/layout/${layoutId}/edge-settings`);
            const data = await response.json();
            this.edgeSettings = data.settings || {};
        } catch (error) {
            console.error('Error loading edge settings:', error);
            this.edgeSettings = {};
        }
    }
    
    async loadLayouts(graphId) {
        try {
            const response = await fetch(`/api/graph/${graphId}/layouts`);
            const data = await response.json();
            
            const select = d3.select('#layout-select');
            select.selectAll('option:not(:first-child)').remove();
            
            data.layouts.forEach(layout => {
                select.append('option')
                    .attr('value', layout.id)
                    .text(layout.name);
            });
            
            if (data.layouts.length > 0) {
                select.property('disabled', false);
                if (this.currentLayout) {
                    select.property('value', this.currentLayout);
                }
            } else {
                select.property('disabled', true);
            }
        } catch (error) {
            console.error('Error loading layouts:', error);
        }
    }
    
    extractRelationshipTypes() {
        console.log('🔍 Extracting relationship types from edges:', this.edges.length);
        
        // Extract unique relationship types from edges
        const types = new Set();
        this.edges.forEach(edge => {
            const type = edge.relationship_type || null;
            types.add(type);
        });
        
        console.log('📊 Found relationship types:', Array.from(types));
        
        this.allRelationshipTypes = Array.from(types).sort((a, b) => {
            // Sort with null/unspecified at the end
            if (a === null) return 1;
            if (b === null) return -1;
            return a.localeCompare(b);
        });
        
        // Initialize all types as active
        this.activeRelationshipTypes = new Set(this.allRelationshipTypes);
        
        console.log('✅ Initialized active relationship types:', this.activeRelationshipTypes.size);
    }
    
    renderRelationshipFilters() {
        console.log('🎨 Rendering relationship filters...');
        
        const filterList = d3.select('#filter-list');
        filterList.selectAll('*').remove();
        
        console.log('📋 All relationship types:', this.allRelationshipTypes);
        
        if (this.allRelationshipTypes.length === 0) {
            console.log('⚠️ No relationship types found');
            filterList.append('div')
                .attr('class', 'filter-item')
                .style('color', '#7f8c8d')
                .style('font-style', 'italic')
                .text('No relationships in this graph');
            return;
        }
        
        // Count edges per relationship type
        const typeCounts = {};
        this.edges.forEach(edge => {
            const type = edge.relationship_type || null;
            typeCounts[type] = (typeCounts[type] || 0) + 1;
        });
        
        console.log('📊 Type counts:', typeCounts);
        
        this.allRelationshipTypes.forEach(type => {
            const item = filterList.append('div')
                .attr('class', 'filter-item');
            
            const checkbox = item.append('input')
                .attr('type', 'checkbox')
                .attr('id', `filter-${type}`)
                .attr('data-type', type)
                .property('checked', this.activeRelationshipTypes.has(type))
                .on('change', (event) => {
                    console.log(`🔄 Toggling relationship type: ${type} to ${event.target.checked}`);
                    this.toggleRelationshipType(type, event.target.checked);
                });
            
            const label = item.append('label')
                .attr('for', `filter-${type}`)
                .text(type === null ? 'Unspecified' : type);
            
            item.append('span')
                .attr('class', 'count')
                .text(`(${typeCounts[type] || 0})`);
        });
        
        console.log('✅ Rendered', this.allRelationshipTypes.length, 'filter checkboxes');
    }
    
    populateRootNodeSelector() {
        console.log('🌳 Populating root node selector...');
        
        const select = d3.select('#root-node-select');
        select.selectAll('option:not(:first-child)').remove();
        
        if (this.nodes.length === 0) {
            console.log('⚠️ No nodes to populate');
            return;
        }
        
        // Sort nodes by label for easier selection
        const sortedNodes = [...this.nodes].sort((a, b) => 
            a.label.localeCompare(b.label)
        );
        
        sortedNodes.forEach(node => {
            select.append('option')
                .attr('value', node.id)
                .text(node.label);
        });
        
        console.log('✅ Populated', sortedNodes.length, 'nodes in selector');
    }
    
    setRootNode(nodeId) {
        console.log('🌳 Setting root node:', nodeId);
        
        this.rootNodeId = nodeId;
        
        if (nodeId) {
            // Compute reachable nodes using BFS
            this.computeReachableNodes();
            
            // Update UI
            d3.select('#clear-root-btn').property('disabled', false);
            
            const rootNode = this.nodes.find(n => n.id === nodeId);
            const infoDiv = d3.select('#root-node-info');
            infoDiv
                .style('display', 'block')
                .text(`Showing ${this.reachableNodes.size} node(s) reachable from "${rootNode?.label || 'Unknown'}"`);
        } else {
            this.reachableNodes.clear();
            d3.select('#clear-root-btn').property('disabled', true);
            d3.select('#root-node-info').style('display', 'none');
        }
        
        // Re-render with new filter
        this.render();
    }
    
    clearRootNode() {
        console.log('🧹 Clearing root node filter');
        
        this.rootNodeId = null;
        this.reachableNodes.clear();
        
        d3.select('#root-node-select').property('value', '');
        d3.select('#clear-root-btn').property('disabled', true);
        d3.select('#root-node-info').style('display', 'none');
        
        this.render();
    }
    
    computeReachableNodes() {
        console.log('🔍 Computing reachable nodes from root:', this.rootNodeId);
        
        this.reachableNodes.clear();
        
        if (!this.rootNodeId) {
            return;
        }
        
        // Build adjacency list from active edges only (filtered by relationship type)
        const adjacency = new Map();
        
        this.edges.forEach(edge => {
            const type = edge.relationship_type || null;
            
            // Only include edges that pass the relationship type filter
            if (!this.activeRelationshipTypes.has(type)) {
                return;
            }
            
            const source = edge.source_id;
            const target = edge.target_id;
            
            // Treat as undirected - add both directions
            if (!adjacency.has(source)) {
                adjacency.set(source, []);
            }
            if (!adjacency.has(target)) {
                adjacency.set(target, []);
            }
            
            adjacency.get(source).push(target);
            adjacency.get(target).push(source);
        });
        
        console.log('📊 Built adjacency list with', adjacency.size, 'nodes');
        
        // BFS traversal
        const queue = [this.rootNodeId];
        const visited = new Set([this.rootNodeId]);
        
        while (queue.length > 0) {
            const current = queue.shift();
            this.reachableNodes.add(current);
            
            const neighbors = adjacency.get(current) || [];
            
            for (const neighbor of neighbors) {
                if (!visited.has(neighbor)) {
                    visited.add(neighbor);
                    queue.push(neighbor);
                }
            }
        }
        
        console.log('✅ Found', this.reachableNodes.size, 'reachable nodes');
    }
    
    toggleRelationshipType(type, isActive) {
        if (isActive) {
            this.activeRelationshipTypes.add(type);
        } else {
            this.activeRelationshipTypes.delete(type);
        }
        
        // If root node is set, recompute reachability with new edge filter
        if (this.rootNodeId) {
            this.computeReachableNodes();
            
            const rootNode = this.nodes.find(n => n.id === this.rootNodeId);
            const infoDiv = d3.select('#root-node-info');
            infoDiv.text(`Showing ${this.reachableNodes.size} node(s) reachable from "${rootNode?.label || 'Unknown'}"`);
        }
        
        // Re-render the graph with filtered edges
        this.render();
    }
    
    selectAllRelationshipTypes() {
        this.activeRelationshipTypes = new Set(this.allRelationshipTypes);
        
        // Update all checkboxes
        d3.selectAll('#filter-list input[type="checkbox"]')
            .property('checked', true);
        
        // Recompute reachability if root node is set
        if (this.rootNodeId) {
            this.computeReachableNodes();
            
            const rootNode = this.nodes.find(n => n.id === this.rootNodeId);
            const infoDiv = d3.select('#root-node-info');
            infoDiv.text(`Showing ${this.reachableNodes.size} node(s) reachable from "${rootNode?.label || 'Unknown'}"`);
        }
        
        this.render();
    }
    
    deselectAllRelationshipTypes() {
        this.activeRelationshipTypes.clear();
        
        // Update all checkboxes
        d3.selectAll('#filter-list input[type="checkbox"]')
            .property('checked', false);
        
        // Recompute reachability if root node is set
        if (this.rootNodeId) {
            this.computeReachableNodes();
            
            const rootNode = this.nodes.find(n => n.id === this.rootNodeId);
            const infoDiv = d3.select('#root-node-info');
            infoDiv.text(`Showing ${this.reachableNodes.size} node(s) reachable from "${rootNode?.label || 'Unknown'}"`);
        }
        
        this.render();
    }
    
    toggleFilterPanel() {
        console.log('🔽 Toggling filter panel...');
        
        const content = d3.select('#filter-content');
        const icon = d3.select('#filter-header .toggle-icon');
        
        const isHidden = content.classed('hidden');
        console.log('Current state - hidden:', isHidden);
        
        content.classed('hidden', !isHidden);
        icon.classed('collapsed', !isHidden);
        
        console.log('New state - hidden:', !isHidden);
    }
    
    render() {
        // Helper function for safe link key generation
        const getLinkId = d => {
            const sourceId = typeof d.source === 'object' ? d.source.id : d.source;
            const targetId = typeof d.target === 'object' ? d.target.id : d.target;
            return `${sourceId}-${targetId}`;
        };
        
        // Prepare node data with positions, filtered by reachability
        let nodeData = this.nodes.map(node => {
            const pos = this.positions[node.id];
            return {
                id: node.id,
                label: node.label,
                type: node.node_type,
                x: pos ? pos[0] : undefined,
                y: pos ? pos[1] : undefined,
                fx: pos ? pos[0] : null,  // Fixed position if we have saved coordinates
                fy: pos ? pos[1] : null
            };
        });
        
        // Apply root node reachability filter
        if (this.rootNodeId && this.reachableNodes.size > 0) {
            nodeData = nodeData.filter(node => this.reachableNodes.has(node.id));
            console.log('🔍 Filtered to', nodeData.length, 'reachable nodes');
        }
        
        // Prepare edge data with visual settings, filtered by active relationship types and reachability
        const linkData = this.edges
            .filter(edge => {
                const type = edge.relationship_type || null;
                
                // Filter by relationship type
                if (!this.activeRelationshipTypes.has(type)) {
                    return false;
                }
                
                // Filter by reachability - both source and target must be reachable
                if (this.rootNodeId && this.reachableNodes.size > 0) {
                    const sourceReachable = this.reachableNodes.has(edge.source_id);
                    const targetReachable = this.reachableNodes.has(edge.target_id);
                    return sourceReachable && targetReachable;
                }
                
                return true;
            })
            .map(edge => ({
                source: edge.source_id,
                target: edge.target_id,
                type: edge.relationship_type,
                settings: this.edgeSettings[edge.relationship_type] || {}
            }));
        
        // Update simulation
        this.simulation.nodes(nodeData);
        this.simulation.force('link').links(linkData);
        
        // Render links with visual settings
        const links = this.linkGroup.selectAll('line')
            .data(linkData, getLinkId);
        
        links.exit().remove();
        
        const linksEnter = links.enter()
            .append('line')
            .attr('class', 'link');
        
        linksEnter.merge(links)
            .attr('stroke', d => d.settings.color || '#95a5a6')
            .attr('stroke-width', d => d.settings.width || 2)
            .attr('stroke-dasharray', d => d.settings.style === 'dashed' ? '5,5' : null);
        
        // Render nodes
        const nodes = this.nodeGroup.selectAll('g')
            .data(nodeData, d => d.id);
        
        nodes.exit().remove();
        
        const nodesEnter = nodes.enter()
            .append('g')
            .attr('class', d => `node ${d.type || ''}`)
            .call(this.drag());
        
        nodesEnter.append('circle')
            .attr('r', 20);
        
        nodesEnter.append('text')
            .attr('dy', 35)
            .text(d => d.label);
        
        // Update existing nodes' classes
        nodes.attr('class', d => `node ${d.type || ''}`);
        
        // Update simulation tick
        this.simulation.on('tick', () => {
            this.linkGroup.selectAll('line')
                .attr('x1', d => d.source.x)
                .attr('y1', d => d.source.y)
                .attr('x2', d => d.target.x)
                .attr('y2', d => d.target.y);
            
            this.nodeGroup.selectAll('g')
                .attr('transform', d => `translate(${d.x},${d.y})`);
        });
        
        // Restart simulation
        this.simulation.alpha(0.3).restart();
    }
    
    drag() {
        function dragstarted(event, d) {
            if (!event.active) this.simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
        }
        
        function dragged(event, d) {
            d.fx = event.x;
            d.fy = event.y;
        }
        
        function dragended(event, d) {
            if (!event.active) this.simulation.alphaTarget(0);
            // Keep the node fixed at its dragged position
            // User can save or reset later
        }
        
        return d3.drag()
            .on('start', dragstarted.bind(this))
            .on('drag', dragged.bind(this))
            .on('end', dragended.bind(this));
    }
    
    async saveLayout() {
        if (!this.currentLayout) {
            this.showStatus('No layout selected', 'error');
            return;
        }
        
        try {
            // Collect current positions from simulation
            const positions = this.simulation.nodes().map(node => ({
                node_id: node.id,
                x: node.x,
                y: node.y
            }));
            
            const response = await fetch(`/api/layout/${this.currentLayout}/positions`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ positions })
            });
            
            if (response.ok) {
                this.showStatus('Layout saved successfully!', 'success');
                
                // Update local positions
                positions.forEach(pos => {
                    this.positions[pos.node_id] = [pos.x, pos.y];
                });
            } else {
                throw new Error('Failed to save layout');
            }
        } catch (error) {
            this.showStatus('Error saving layout: ' + error.message, 'error');
        }
    }
    
    clearVisualization() {
        // Remove all existing SVG elements
        this.linkGroup.selectAll('*').remove();
        this.nodeGroup.selectAll('*').remove();
        
        // Stop the simulation
        if (this.simulation) {
            this.simulation.stop();
        }
    }
    
    async createGraph() {
        console.log("🧪 entering createGraph()...");
        const graphName = prompt('Enter a name for the new graph:');
        
        if (!graphName || graphName.trim() === '') {
            return;
        }
        
        try {
            const response = await fetch('/api/graphs', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ name: graphName.trim() })
            });
            
            if (response.ok) {
                const data = await response.json();
                this.showStatus(`Graph "${data.graph.name}" created successfully!`, 'success');
                
                // Reload graph list and select the new graph
                await this.loadGraphs(data.graph.id);
            } else {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to create graph');
            }
        } catch (error) {
            this.showStatus('Error creating graph: ' + error.message, 'error');
        }
    }
    
    resetPositions() {
        // Unfix all nodes and restart simulation
        this.simulation.nodes().forEach(node => {
            node.fx = null;
            node.fy = null;
        });
        
        this.simulation.alpha(1).restart();
        this.showStatus('Positions reset - drag nodes to rearrange', 'success');
    }
    
    handleResize() {
        const container = d3.select('#graph-container');
        this.width = container.node().clientWidth;
        this.height = container.node().clientHeight;
        
        this.svg
            .attr('width', this.width)
            .attr('height', this.height);
        
        this.simulation
            .force('center', d3.forceCenter(this.width / 2, this.height / 2))
            .alpha(0.3)
            .restart();
    }
    
    showStatus(message, type = 'info') {
        const status = d3.select('#status');
        status
            .text(message)
            .attr('class', `status ${type}`)
            .style('display', 'block');
        
        // Auto-hide after 3 seconds
        setTimeout(() => {
            status.style('display', 'none');
        }, 3000);
    }
}

// Initialize the application when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new GraphVisualizer();
});
