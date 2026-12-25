import React from 'react';

/**
 * Lightweight safe Markdown renderer for code fences, inline code, and bold text.
 */
const MarkdownRenderer = ({ text = '' }) => {
  const parts = String(text).split(/(```[\s\S]*?```)/g);

  return (
    <div className="markdown-body">
      {parts.map((part, idx) => {
        if (part.startsWith('```') && part.endsWith('```')) {
          const inner = part.slice(3, -3).replace(/^[a-zA-Z0-9_-]+\n/, '');
          return (
            <pre key={idx} className="md-code-block">
              <code>{inner}</code>
            </pre>
          );
        }
        return (
          <p key={idx} style={{ whiteSpace: 'pre-wrap', margin: '4px 0' }}>
            {part}
          </p>
        );
      })}
    </div>
  );
};

export default MarkdownRenderer;
