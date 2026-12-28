import React from 'react';
const CharacterBadge = ({ character }) => (
  <div className="character-badge" style={{ backgroundColor: character.color_theme }}>
    {character.name}
  </div>
);
export default CharacterBadge;
