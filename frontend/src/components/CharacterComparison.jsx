import React, { useState } from 'react';
import './CharacterComparison.css';

const CharacterComparison = ({ characters }) => {
  const [selectedChars, setSelectedChars] = useState(['jarvis', 'friday']);

  const comparisonMetrics = [
    { name: 'Formality', jarvis: 95, friday: 60, ultron: 70, doom: 90 },
    { name: 'Friendliness', jarvis: 85, friday: 95, ultron: 20, doom: 30 },
    { name: 'Efficiency', jarvis: 90, friday: 85, ultron: 95, doom: 95 },
    { name: 'Humor', jarvis: 40, friday: 80, ultron: 60, doom: 20 }
  ];

  return (
    <div className="character-comparison">
      <h2>Character Comparison</h2>
      <div className="comparison-grid">
        <div className="metric-labels">
          {comparisonMetrics.map(metric => (
            <div key={metric.name} className="metric-name">{metric.name}</div>
          ))}
        </div>
        {selectedChars.map(char => (
          <div key={char} className="character-column">
            <h3>{char.toUpperCase()}</h3>
            {comparisonMetrics.map(metric => (
              <div key={metric.name} className="metric-bar">
                <div 
                  className="bar-fill" 
                  style={{ width: \\%\ }}
                />
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
};

export default CharacterComparison;
