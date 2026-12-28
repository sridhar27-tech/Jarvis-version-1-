import React, { useState, useEffect } from 'react';
import './CharacterSelector.css';

const CharacterSelector = ({ onCharacterChange }) => {
  const [characters, setCharacters] = useState([]);
  const [currentCharacter, setCurrentCharacter] = useState(null);

  useEffect(() => {
    fetchCharacters();
    fetchCurrentCharacter();
  }, []);

  const fetchCharacters = async () => {
    try {
      const response = await fetch('/api/characters');
      const data = await response.json();
      setCharacters(data.characters);
    } catch (error) {
      console.error('Error fetching characters:', error);
    }
  };

  const fetchCurrentCharacter = async () => {
    try {
      const response = await fetch('/api/character/current');
      const data = await response.json();
      setCurrentCharacter(data.character);
    } catch (error) {
      console.error('Error fetching current character:', error);
    }
  };

  const selectCharacter = async (characterName) => {
    try {
      const response = await fetch('/api/character/select', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: characterName })
      });
      const data = await response.json();
      if (data.success) {
        setCurrentCharacter(data.character);
        if (onCharacterChange) {
          onCharacterChange(data.character);
        }
      }
    } catch (error) {
      console.error('Error selecting character:', error);
    }
  };

  return (
    <div className=\"character-selector\">
      <h2>Select AI Character</h2>
      <div className=\"character-grid\">
        {characters.map((char) => (
          <div
            key={char.name}
            className={\character-card \\}
            onClick={() => selectCharacter(char.name.toLowerCase())}
            style={{ borderColor: char.color_theme }}
          >
            <h3>{char.name}</h3>
            <p>{char.description}</p>
            <span className=\"personality\">{char.personality}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default CharacterSelector;
