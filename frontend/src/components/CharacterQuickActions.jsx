import React from 'react';
import './QuickActions.css';

const CharacterQuickActions = ({ character, onAction }) => {
  const actions = {
    jarvis: ['Status Report', 'System Check', 'Schedule Review', 'Analytics'],
    friday: ['Quick Task', 'Send Message', 'Set Reminder', 'Check Updates'],
    ultron: ['Analyze Data', 'Run Simulation', 'Execute Protocol', 'Override'],
    doom: ['Issue Command', 'View Reports', 'Deploy Action', 'Assert Control']
  };

  const currentActions = actions[character?.name?.toLowerCase()] || actions.jarvis;

  return (
    <div className="quick-actions">
      <h3>Quick Actions</h3>
      <div className="actions-grid">
        {currentActions.map((action, idx) => (
          <button
            key={idx}
            className="action-button"
            onClick={() => onAction(action)}
          >
            {action}
          </button>
        ))}
      </div>
    </div>
  );
};

export default CharacterQuickActions;
