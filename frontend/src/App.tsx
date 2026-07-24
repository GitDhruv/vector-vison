import React, { useState, FormEvent, ChangeEvent } from 'react';
import styles from './App.module.css';  // ✅ use CSS module

// Define the shape of the response object
interface Source {
  filename: string;
  chunk_number: number;
  start_line: number;
  end_line: number;
}

interface QueryResponse {
  answer?: string;
  error?: string;
  sources?: Source[];
}

function App() {
  const [query, setQuery] = useState<string>('');
  const [response, setResponse] = useState<QueryResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);

  const handleSearch = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!query) return;
    setLoading(true);
    try {
      const res = await fetch('/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query }),
      });
      const data: QueryResponse = await res.json();
      setResponse(data);
    } catch (err) {
      console.error(err);
      setResponse({ error: 'Failed to fetch response' });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={styles.appContainer}>
      <header className={styles.appHeader}>
        <h1>🔍 Data Lens</h1>
        <p>Ask natural language questions & generate Postgres SQL queries</p>
      </header>
      <main className={styles.mainContent}>
        <form onSubmit={handleSearch} className={styles.searchForm}>
          <input
            type="text"
            placeholder="Ask a question about your database schemas..."
            value={query}
            onChange={(e: ChangeEvent<HTMLInputElement>) => setQuery(e.target.value)}
          />
          <button type="submit" disabled={loading}>
            {loading ? 'Analyzing...' : 'Search'}
          </button>
        </form>

        {response && (
          <div className={styles.responseCard}>
            <h3>Answer</h3>
            <p>{response.answer || response.error}</p>
            {response.sources && (
              <div className={styles.sourcesSection}>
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
