import React, { useState } from 'react';
import './App.css';

function App() {
  const [query, setQuery] = useState('');
  const [response, setResponse] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query) return;
    setLoading(true);
    try {
      const res = await fetch('/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query }),
      });
      const data = await res.json();
      setResponse(data);
    } catch (err) {
      console.error(err);
      setResponse({ error: 'Failed to fetch response' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      <header className="app-header">
        <h1>🔍 Data Lens</h1>
        <p>Ask natural language questions & generate Postgres SQL queries</p>
      </header>
      <main className="main-content">
        <form onSubmit={handleSearch} className="search-form">
          <input
            type="text"
            placeholder="Ask a question about your database schemas..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button type="submit" disabled={loading}>
            {loading ? 'Analyzing...' : 'Search'}
          </button>
        </form>

        {response && (
          <div className="response-card">
            <h3>Answer</h3>
            <p>{response.answer || response.error}</p>
            {response.sources && (
              <div className="sources-section">
                <h4>Sources</h4>
                <ul>
                  {response.sources.map((src, idx) => (
                    <li key={idx}>
                      <strong>{src.filename}</strong> (Chunk #{src.chunk_number}, Lines {src.start_line}-{src.end_line})
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
