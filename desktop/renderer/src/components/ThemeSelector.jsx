import React from 'react';

const THEMES = [
  { id: 'dark', label: 'Iron Man Dark' },
  { id: 'cyberpunk', label: 'Cyberpunk Neon' },
  { id: 'light', label: 'Minimal Light' },
];

const ThemeSelector = ({ theme, onChange }) => {
  return (
    <select
      aria-label="Select theme"
      className="header-btn"
      value={theme}
      onChange={(e) => onChange(e.target.value)}
    >
      {THEMES.map((item) => (
        <option key={item.id} value={item.id}>
          {item.label}
        </option>
      ))}
    </select>
  );
};

export default ThemeSelector;
