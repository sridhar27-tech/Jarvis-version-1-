export const characterAnimations = {
  jarvis: {
    type: 'pulse',
    color: '#00A8FF',
    speed: 'smooth',
    pattern: 'circular'
  },
  friday: {
    type: 'wave',
    color: '#9B59B6',
    speed: 'fast',
    pattern: 'linear'
  },
  ultron: {
    type: 'glitch',
    color: '#E74C3C',
    speed: 'erratic',
    pattern: 'chaotic'
  },
  doom: {
    type: 'surge',
    color: '#2ECC71',
    speed: 'powerful',
    pattern: 'geometric'
  }
};

export const getCharacterAnimation = (character) => {
  return characterAnimations[character] || characterAnimations.jarvis;
};
