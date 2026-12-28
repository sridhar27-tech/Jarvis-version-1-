export const saveCharacterPreference = (character) => {
  localStorage.setItem('preferredCharacter', character);
};
export const loadCharacterPreference = () => {
  return localStorage.getItem('preferredCharacter') || 'jarvis';
};
