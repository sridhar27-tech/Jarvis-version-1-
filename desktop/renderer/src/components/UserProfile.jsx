import React from 'react';

const UserProfile = ({ user, onLoginClick, onLogout }) => {
  if (!user) {
    return (
      <button type="button" className="header-btn" onClick={onLoginClick}>
        Sign In
      </button>
    );
  }

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
      <span style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
        {user.username}
      </span>
      <button type="button" className="header-btn" onClick={onLogout}>
        Logout
      </button>
    </div>
  );
};

export default UserProfile;
