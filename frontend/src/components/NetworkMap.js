import React, { useEffect, useRef } from 'react';
import * as d3 from 'd3';
import { useAlertsStore } from '../store/alertsStore';

const NetworkMap = () => {
  const svgRef = useRef(null);
  const { alerts } = useAlertsStore();
  
  useEffect(() => {
    if (!svgRef.current || !alerts || alerts.length === 0) return;
    
    // Clear previous visualization
    d3.select(svgRef.current).selectAll("*").remove();
    
    // Extract unique nodes from alerts
    const nodes = [];
    const nodeMap = new Map();
    const links = [];
    
    // Add server node
    nodes.push({
      id: "server",
      name: "Server",
      type: "server",
      radius: 20,
      color: "#4299E1" // blue
    });
    nodeMap.set("server", 0);
    
    // Process alerts to extract nodes and links
    alerts.forEach(alert => {
      const sourceIp = alert.source_ip || "unknown";
      const target = alert.target || "server";
      
      // Add source node if not exists
      if (!nodeMap.has(sourceIp)) {
        const nodeIndex = nodes.length;
        nodes.push({
          id: sourceIp,
          name: sourceIp,
          type: "source",
          radius: 10,
          color: "#F56565" // red for attackers
        });
        nodeMap.set(sourceIp, nodeIndex);
      }
      
      // Add target node if not exists and it's not the server
      if (target !== "server" && !nodeMap.has(target)) {
        const nodeIndex = nodes.length;
        nodes.push({
          id: target,
          name: target,
          type: "target",
          radius: 12,
          color: "#68D391" // green for targets
        });
        nodeMap.set(target, nodeIndex);
      }
      
      // Add link
      links.push({
        source: nodeMap.get(sourceIp),
        target: nodeMap.get(target === "server" ? "server" : target),
        value: alert.threat_score || 0.5,
        type: alert.attack_type || "unknown"
      });
    });
    
    // Set up the SVG
    const svg = d3.select(svgRef.current);
    const width = svg.node().getBoundingClientRect().width;
    const height = svg.node().getBoundingClientRect().height;
    
    // Create a force simulation
    const simulation = d3.forceSimulation(nodes)
      .force("link", d3.forceLink(links).id(d => d.id))
      .force("charge", d3.forceManyBody().strength(-300))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .force("collision", d3.forceCollide().radius(d => d.radius * 1.5));
    
    // Create links
    const link = svg.append("g")
      .selectAll("line")
      .data(links)
      .join("line")
      .attr("stroke", d => {
        // Color based on attack type
        switch(d.type) {
          case "brute_force": return "#F56565"; // red
          case "sql_injection": return "#ED8936"; // orange
          case "port_scan": return "#ECC94B"; // yellow
          case "data_exfiltration": return "#9F7AEA"; // purple
          case "ransomware": return "#F687B3"; // pink
          default: return "#A0AEC0"; // gray
        }
      })
      .attr("stroke-width", d => Math.max(1, d.value * 5))
      .attr("stroke-opacity", 0.6);
    
    // Create nodes
    const node = svg.append("g")
      .selectAll("circle")
      .data(nodes)
      .join("circle")
      .attr("r", d => d.radius)
      .attr("fill", d => d.color)
      .call(drag(simulation));
    
    // Add labels
    const label = svg.append("g")
      .selectAll("text")
      .data(nodes)
      .join("text")
      .text(d => d.name)
      .attr("font-size", 10)
      .attr("dx", d => d.radius + 5)
      .attr("dy", 4)
      .attr("fill", "#4A5568");
    
    // Update positions on simulation tick
    simulation.on("tick", () => {
      link
        .attr("x1", d => d.source.x)
        .attr("y1", d => d.source.y)
        .attr("x2", d => d.target.x)
        .attr("y2", d => d.target.y);
      
      node
        .attr("cx", d => d.x = Math.max(d.radius, Math.min(width - d.radius, d.x)))
        .attr("cy", d => d.y = Math.max(d.radius, Math.min(height - d.radius, d.y)));
      
      label
        .attr("x", d => d.x)
        .attr("y", d => d.y);
    });
    
    // Drag functionality
    function drag(simulation) {
      function dragstarted(event) {
        if (!event.active) simulation.alphaTarget(0.3).restart();
        event.subject.fx = event.subject.x;
        event.subject.fy = event.subject.y;
      }
      
      function dragged(event) {
        event.subject.fx = event.x;
        event.subject.fy = event.y;
      }
      
      function dragended(event) {
        if (!event.active) simulation.alphaTarget(0);
        event.subject.fx = null;
        event.subject.fy = null;
      }
      
      return d3.drag()
        .on("start", dragstarted)
        .on("drag", dragged)
        .on("end", dragended);
    }
    
    return () => {
      simulation.stop();
    };
  }, [alerts]);
  
  return (
    <svg ref={svgRef} width="100%" height="100%" className="border border-gray-200 dark:border-gray-700 rounded-lg"></svg>
  );
};

export default NetworkMap;