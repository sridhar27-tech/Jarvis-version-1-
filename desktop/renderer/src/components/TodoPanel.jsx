import React, { useState } from 'react';

const TodoPanel = ({ onClose }) => {
  const [todos, setTodos] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('jarvis_todos') || '[]');
    } catch {
      return [];
    }
  });
  const [input, setInput] = useState('');

  const persist = (next) => {
    setTodos(next);
    localStorage.setItem('jarvis_todos', JSON.stringify(next));
  };

  const addTodo = (e) => {
    e.preventDefault();
    if (!input.trim()) return;
    persist([...todos, { id: Date.now(), text: input.trim(), done: false }]);
    setInput('');
  };

  const toggle = (id) => {
    persist(todos.map((t) => (t.id === id ? { ...t, done: !t.done } : t)));
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true">
      <div className="modal-panel">
        <h2>Tasks & TODOs</h2>
        <form onSubmit={addTodo} style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
          <input
            style={{ flex: 1, padding: '8px', borderRadius: '6px' }}
            placeholder="New task..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" className="header-btn">Add</button>
        </form>
        <div className="command-list">
          {todos.map((t) => (
            <button key={t.id} type="button" className="command-item" onClick={() => toggle(t.id)}>
              <span style={{ textDecoration: t.done ? 'line-through' : 'none' }}>{t.text}</span>
              <small>{t.done ? 'Done' : 'Open'}</small>
            </button>
          ))}
        </div>
        <div className="modal-actions">
          <button type="button" className="header-btn" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
};

export default TodoPanel;
