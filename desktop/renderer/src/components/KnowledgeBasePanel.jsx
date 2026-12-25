import React, { useState } from 'react';
import axios from 'axios';

const KnowledgeBasePanel = ({ backendUrl, onClose }) => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [uploadStatus, setUploadStatus] = useState('');

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    try {
      const res = await axios.post(`${backendUrl}/api/rag/search`, {
        query: query.trim(),
        n_results: 5,
      });
      setResults(res.data.results || []);
    } catch (err) {
      setUploadStatus(`Search error: ${err.message}`);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append('file', file);
    setUploadStatus('Uploading document...');
    try {
      await axios.post(`${backendUrl}/api/rag/upload`, form);
      setUploadStatus(`Uploaded ${file.name} to knowledge base.`);
    } catch (err) {
      setUploadStatus(`Upload failed: ${err.message}`);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <h2>Knowledge Base (RAG)</h2>
        <div className="form-group">
          <label htmlFor="rag-file">Upload Document (PDF, TXT, DOCX)</label>
          <input id="rag-file" type="file" onChange={handleFileUpload} />
        </div>
        {uploadStatus && <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>{uploadStatus}</p>}

        <form onSubmit={handleSearch} style={{ marginTop: '12px' }}>
          <div className="form-group">
            <label htmlFor="rag-query">Search Knowledge Base</label>
            <input
              id="rag-query"
              placeholder="Search indexed documents..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <button type="submit" className="header-btn">Search</button>
        </form>

        <div style={{ marginTop: '12px', maxHeight: '180px', overflowY: 'auto' }}>
          {results.map((item, idx) => (
            <div key={idx} className="kb-result-item">
              {item.content || JSON.stringify(item)}
            </div>
          ))}
        </div>

        <div className="modal-actions">
          <button type="button" className="header-btn" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
};

export default KnowledgeBasePanel;
