import ReactDOM from 'react-dom/client';

// Ensure the root element exists and is typed correctly
const container = document.getElementById('root');
if (!container) {
  throw new Error("Root element not found. Make sure 'index.html' has a <div id='root'></div>");
}

// This project uses the static UI defined in public/index.html.
// Keep the React root mounted but render nothing to avoid a second UI.
const root = ReactDOM.createRoot(container as HTMLElement);
root.render(null);
