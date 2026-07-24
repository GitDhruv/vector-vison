import React from "react";
import ReactFlow, { Background, Controls } from "react-flow-renderer";

const nodes = [
  { id: "1", type: "input", data: { label: "Liquibase Migration" }, position: { x: 100, y: 50 } },
  { id: "2", data: { label: "Deploy to GCP Bucket" }, position: { x: 300, y: 150 } },
  { id: "3", type: "output", data: { label: "Validate SQL Perf" }, position: { x: 500, y: 250 } },
];

const edges = [
  { id: "e1-2", source: "1", target: "2" },
  { id: "e2-3", source: "2", target: "3" },
];

export default function WorkflowDesigner() {
  return (
    <div style={{ height: 600 }}>
      <ReactFlow nodes={nodes} edges={edges}>
        <Background />
        <Controls />
      </ReactFlow>
    </div>
  );
}
