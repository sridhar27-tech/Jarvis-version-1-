# Testing Guide

## Running Tests

### Backend Tests
\\\ash
cd backend
pytest tests/ -v
pytest tests/ --cov
\\\

### Frontend Tests
\\\ash
cd frontend
npm test
npm run test:coverage
\\\

## Writing Tests

### Python Example
\\\python
def test_character_selection():
    manager = CharacterManager()
    assert manager.set_character('jarvis') == True
\\\

### JavaScript Example
\\\javascript
test('renders character selector', () => {
  render(<CharacterSelector />);
  expect(screen.getByText('JARVIS')).toBeInTheDocument();
});
\\\

## CI/CD

Tests run automatically on push via GitHub Actions.
