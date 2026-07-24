import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import Login from "./Pages/Login";
import UserPage from "./Pages/UserPage"; // or HelpPage if that’s your file

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/UserPage" element={<UserPage />} />
      </Routes>
    </Router>
  );
}

export default App;
