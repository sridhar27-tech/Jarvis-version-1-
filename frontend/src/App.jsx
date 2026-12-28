import React, { useState, useEffect } from 'react';
import CharacterSelector from './components/CharacterSelector';
import { getCharacterAnimation } from './utils/characterAnimations';
import './App.css';

function App() {
  const [currentCharacter, setCurrentCharacter] = useState(null);
  const [showCharacterSelector, setShowCharacterSelector] = useState(false);
  const [animation, setAnimation] = useState(null);

  useEffect(() => {
    if (currentCharacter) {
      const anim = getCharacterAnimation(currentCharacter.name.toLowerCase());
      setAnimation(anim);
      document.documentElement.style.setProperty('--theme-color', anim.color);
    }
  }, [currentCharacter]);

  const handleCharacterChange = (character) => {
    setCurrentCharacter(character);
    setShowCharacterSelector(false);
  };

  return (
    <div className=\"App\" style={{ '--theme-color': animation?.color }}>
      <header className=\"app-header\">
        <h1>{currentCharacter?.name || 'JARVIS'} AI Assistant</h1>
        <button 
          className=\"character-toggle\"
          onClick={() => setShowCharacterSelector(!showCharacterSelector)}
        >
          Change Character
        </button>
      </header>

      {showCharacterSelector && (
        <CharacterSelector onCharacterChange={handleCharacterChange} />
      )}

      <main className=\"app-main\">
        <div className=\"ai-interface\" data-character={currentCharacter?.name.toLowerCase()}>
          {/* Main AI interface content */}
          <div className=\"status-indicator\" style={{ borderColor: animation?.color }}>
            {currentCharacter?.name || 'JARVIS'} Online
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
