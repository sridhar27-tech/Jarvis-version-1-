import React from 'react';

const ConversationExportButton = ({ messages = [] }) => {
  const downloadFile = (content, filename, type) => {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleExportMarkdown = () => {
    const lines = ['# JARVIS Conversation Export', ''];
    messages.forEach((m) => {
      lines.push(`### ${m.role === 'user' ? 'You' : 'JARVIS'} (${m.timestamp || ''})`);
      lines.push(m.content || '');
      lines.push('');
    });
    downloadFile(lines.join('\n'), 'jarvis-chat.md', 'text/markdown');
  };

  return (
    <button
      type="button"
      className="header-btn"
      onClick={handleExportMarkdown}
      title="Export chat as Markdown"
    >
      Export MD
    </button>
  );
};

export default ConversationExportButton;
