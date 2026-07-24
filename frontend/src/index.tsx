import React from 'react';
import ReactDOM from 'react-dom/client';
import './App.css';
import App from './App';

// Ensure the root element exists and is typed correctly
const container = document.getElementById('root');
if (!container) {
  throw new Error("Root element not found. Make sure 'index.html' has a <div id='root'></div>");
}

const root = ReactDOM.createRoot(container as HTMLElement);

root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
