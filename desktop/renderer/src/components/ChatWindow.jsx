/**
 * JARVIS Desktop - Chat Window Component
 * Displays conversation messages in a scrollable container.
 */

import React, { useEffect, useRef } from 'react';
import MessageBubble from './MessageBubble';

const ChatWindow = ({ messages, isLoading }) => {
  const messagesEndRef = useRef(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  return (
    <div className="chat-window">
      {messages.length === 0 && (
        <div className="empty-state">
          <div className="empty-icon">🤖</div>
          <h2>Welcome to JARVIS</h2>
          <p>Your personal AI assistant is ready to help.</p>
          <div className="suggestions">
            <div className="suggestion">Try asking about the time</div>
            <div className="suggestion">Search for information</div>
            <div className="suggestion">Or just say hello!</div>
          </div>
        </div>
      )}

      {messages.map((message, index) => (
        <MessageBubble
          key={index}
          role={message.role}
          content={message.content}
          timestamp={message.timestamp}
          isVoice={message.isVoice}
          isError={message.isError}
        />
      ))}

      {isLoading && (
        <div className="loading-indicator">
          <div className="loading-dots">
            <div className="dot"></div>
            <div className="dot"></div>
            <div className="dot"></div>
          </div>
          <span>JARVIS is thinking...</span>
        </div>
      )}

      <div ref={messagesEndRef} />
    </div>
  );
};

export default ChatWindow;
