import React, { useState } from "react";
import {
  Typography,
  TextField,
  Button,
  Card,
  CardContent,
} from "@mui/material";
import { Bar } from "react-chartjs-2";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from "chart.js";

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

export default function HelpPage() {
  const [prompt, setPrompt] = useState("");
  const [sqlQuery, setSqlQuery] = useState("");
  const [chartData, setChartData] = useState<any>(null);

  const handleSubmit = () => {
    // Mock logic: generate SQL + chart if prompt mentions "revenue"
    if (prompt.toLowerCase().includes("revenue")) {
      setSqlQuery(
        "SELECT region, SUM(revenue) AS total_revenue\nFROM sales\nWHERE quarter IN ('Q1 2024','Q2 2024')\nGROUP BY region;"
      );

      setChartData({
        labels: ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East & Africa"],
        datasets: [
          {
            label: "Q1 2024",
            data: [35828532, 28736536, 40147738, 10311245, 6102021],
            backgroundColor: "rgba(153, 102, 255, 0.5)",
          },
          {
            label: "Q2 2024",
            data: [42593104, 31203912, 48892110, 12605604, 7326118],
            backgroundColor: "rgba(75, 192, 192, 0.7)",
          },
        ],
      });
    } else {
      setSqlQuery(`-- SQL generated for prompt: "${prompt}"`);
      setChartData(null);
    }
  };

  return (
    <div style={{ padding: 40 }}>
      <Typography variant="h4" gutterBottom align="center">
        How can I help you today?
      </Typography>

      <TextField
        label="Type your request..."
        fullWidth
        margin="normal"
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
      />

      <Button
        variant="contained"
        color="primary"
        style={{ marginTop: 20 }}
        onClick={handleSubmit}
      >
        Generate
      </Button>

      {sqlQuery && (
        <Card style={{ marginTop: 30 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Generated SQL Query
            </Typography>
            <pre style={{ background: "#f5f5f5", padding: 10 }}>
              {sqlQuery}
            </pre>
          </CardContent>
        </Card>
      )}

      {chartData && (
        <Card style={{ marginTop: 30, padding: 20 }}>
          <Typography variant="h6" gutterBottom>
            Visualization
          </Typography>
          <Bar data={chartData} />
        </Card>
      )}
    </div>
  );
}
