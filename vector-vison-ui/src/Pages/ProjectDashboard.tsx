import React from "react";
import { Button } from "@mui/material";
import { useNavigate } from "react-router-dom";

export default function ProjectDashboard() {
  const navigate = useNavigate();

  return (
    <div style={{ padding: 40 }}>
      <h1>Project Dashboard</h1>
      <Button onClick={() => navigate("/lens")}>Go to Data Lens</Button>
      <Button onClick={() => navigate("/dictionary")}>Data Dictionary</Button>
      <Button onClick={() => navigate("/workflow")}>Workflow Designer</Button>
      <Button onClick={() => navigate("/reports")}>Reporting Console</Button>
      <Button onClick={() => navigate("/ai")}>AI Assistant</Button>
      <Button onClick={() => navigate("/deploy")}>Deployment Dashboard</Button>
    </div>
  );
}
