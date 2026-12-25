import React, { createContext, useContext, useState } from 'react';
import { THEMES } from './colors';

const ThemeContext = createContext({
  themeName: 'dark',
  colors: THEMES.dark,
  setThemeName: () => {},
});

export function ThemeProvider({ children }) {
  const [themeName, setThemeName] = useState('dark');
  const colors = THEMES[themeName] || THEMES.dark;

  return (
    <ThemeContext.Provider value={{ themeName, colors, setThemeName }}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme() {
  return useContext(ThemeContext);
}
