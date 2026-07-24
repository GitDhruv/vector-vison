import React, { useState } from "react";
import {
  Button,
  TextField,
  Typography,
  RadioGroup,
  FormControlLabel,
  Radio,
  Link,
} from "@mui/material";
import { useNavigate } from "react-router-dom";

export default function Login() {
  const navigate = useNavigate();
  const [role, setRole] = useState("user");
  const [isRegister, setIsRegister] = useState(false);
  const [projectName, setProjectName] = useState("");

  const handleSubmit = () => {
    if (isRegister) {
      // Registration logic placeholder
      alert(`Account created successfully for project: ${projectName}`);
      setIsRegister(false);
    } else {
      // Authentication logic placeholder
      // Redirect to HelpPage after login
      navigate("/UserPage", { state: { projectName, role } });
    }
  };

  return (
    <div
      style={{
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        height: "100vh",
        background: "#f0f2f5",
      }}
    >
      <div
        style={{
          width: 420,
          padding: 30,
          borderRadius: 12,
          background: "#fff",
          boxShadow: "0 4px 12px rgba(0,0,0,0.1)",
        }}
      >
        <Typography variant="h5" gutterBottom align="center">
          {isRegister ? "Create Account" : "Sign In"}
        </Typography>

        {isRegister && (
          <TextField
            label="Project Name"
            fullWidth
            margin="normal"
            placeholder="e.g. Vector Vision"
            value={projectName}
            onChange={(e) => setProjectName(e.target.value)}
          />
        )}

        <TextField label="Email" fullWidth margin="normal" />
        <TextField label="Password" type="password" fullWidth margin="normal" />

        {isRegister && (
          <TextField
            label="Confirm Password"
            type="password"
            fullWidth
            margin="normal"
          />
        )}

        {!isRegister && (
          <>
            <Typography variant="subtitle1" style={{ marginTop: 20 }}>
              Sign in as:
            </Typography>
            <RadioGroup
              value={role}
              onChange={(e) => setRole(e.target.value)}
              row
            >
              <FormControlLabel value="user" control={<Radio />} label="User" />
              <FormControlLabel value="admin" control={<Radio />} label="Admin" />
            </RadioGroup>
          </>
        )}

        <Button
          variant="contained"
          color="primary"
          fullWidth
          style={{ marginTop: 20 }}
          onClick={handleSubmit}
        >
          {isRegister ? "Create Account" : "Login"}
        </Button>

        <Typography
          variant="body2"
          align="center"
          style={{ marginTop: 20 }}
        >
          {isRegister ? (
            <>
              Already have an account?{" "}
              <Link component="button" onClick={() => setIsRegister(false)}>
                Sign In
              </Link>
            </>
          ) : (
            <>
              Don’t have an account?{" "}
              <Link component="button" onClick={() => setIsRegister(true)}>
                Create Account
              </Link>
            </>
          )}
        </Typography>
      </div>
    </div>
  );
}
