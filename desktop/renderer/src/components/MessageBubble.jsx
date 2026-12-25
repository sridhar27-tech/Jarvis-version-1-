/**
 * JARVIS Desktop - Message Bubble Component
 * Individual message display with role-based styling.
 */

import React from 'react';
import MarkdownRenderer from './MarkdownRenderer';

const MessageBubble = ({ role, content, timestamp, isVoice, isError }) => {
  const formatTime = (isoString) => {
    if (!isoString) return '';
    const date = new Date(isoString);
    return date.toLocaleTimeString('en-US', { 
      hour: '2-digit', 
      minute: '2-digit'
    });
  };

  const bubbleClass = `message-bubble ${role} ${isError ? 'error' : ''}`;

  return (
    <div className={bubbleClass}>
      <div className="message-header">
        <span className="message-role">
          {role === 'user' ? '👤 You' : '🤖 JARVIS'}
        </span>
        {isVoice && <span className="voice-indicator">🎤</span>}
        <span className="message-time">{formatTime(timestamp)}</span>
      </div>
      
      <div className="message-content">
        <MarkdownRenderer text={content} />
      </div>
    </div>
  );
};

export default MessageBubble;
