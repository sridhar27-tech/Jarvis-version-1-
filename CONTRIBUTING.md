# Contributing to JARVIS AI Assistant

Thank you for your interest in contributing to JARVIS! This document provides guidelines and instructions for contributing.

## 🤝 How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in Issues
2. Create a new issue with:
   - Clear title describing the bug
   - Steps to reproduce
   - Expected vs actual behavior
   - System information (OS, Python version, Node version)
   - Logs or screenshots if applicable

### Suggesting Features

1. Check existing feature requests
2. Create a new issue with:
   - Clear description of the feature
   - Use case and benefits
   - Possible implementation approach
   - Any related examples or references

### Code Contributions

#### Getting Started

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/YOUR_USERNAME/jarvis.git
   ```
3. Create a feature branch:
   ```bash
   git checkout -b feature/your-feature-name
   ```

#### Development Setup

Follow the SETUP_GUIDE.md for initial setup, then:

1. **Backend Development**:
   ```bash
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Desktop Development**:
   ```bash
   cd desktop
   npm install
   npm run dev
   ```

#### Coding Standards

**Python (Backend & CLI)**:
- Follow PEP 8 style guide
- Use type hints where possible
- Add docstrings to functions and classes
- Keep functions focused and small
- Write descriptive variable names

**JavaScript/React (Desktop)**:
- Use ES6+ features
- Follow Airbnb style guide
- Use functional components with hooks
- Add PropTypes or TypeScript types
- Keep components small and reusable

**General**:
- Write clear commit messages
- Add comments for complex logic
- Update documentation for new features
- Include error handling
- Test your changes thoroughly

#### Commit Message Format

Use conventional commits format:

```
type(scope): subject

body (optional)

footer (optional)
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting)
- `refactor`: Code refactoring
- `test`: Adding tests
- `chore`: Maintenance tasks

**Examples**:
```
feat(skills): add weather skill with OpenWeather API
fix(voice): resolve microphone permission error on Windows
docs(readme): update installation instructions
```

#### Pull Request Process

1. Update documentation if needed
2. Add tests for new features
3. Ensure all tests pass
4. Update CHANGELOG.md
5. Create pull request with:
   - Clear description of changes
   - Link to related issues
   - Screenshots/videos for UI changes
   - Testing steps

### Adding New Skills

Skills are modular capabilities. To add a new skill:

1. Create a new file in `backend/core/skills/`:
   ```python
   from .base_skill import BaseSkill
   
   class MySkill(BaseSkill):
       def can_handle(self, query: str) -> bool:
           # Determine if this skill handles the query
           return "keyword" in query.lower()
       
       def execute(self, query: str, context=None) -> str:
           # Perform the skill action
           return "Skill response"
   ```

2. Register in `backend/core/skills/__init__.py`:
   ```python
   from .my_skill import my_skill
   
   ALL_SKILLS = [
       # ... existing skills
       my_skill
   ]
   ```

3. Add tests for your skill
4. Update documentation

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest tests/
```

### Desktop Tests
```bash
cd desktop
npm test
```

### Manual Testing
- Test all features after changes
- Verify on Windows 10 and 11
- Check voice features with actual microphone
- Test CLI commands
- Verify error handling

## 📝 Documentation

Update relevant documentation:
- README.md - For user-facing changes
- SETUP_GUIDE.md - For installation changes
- CHANGELOG.md - For all changes
- Code comments - For complex logic
- API docs - For endpoint changes

## 🎨 UI/UX Changes

For desktop app changes:
- Maintain Iron Man theme consistency
- Ensure responsive design
- Test on different screen sizes
- Verify color contrast for accessibility
- Keep animations smooth (60fps)

## 🔍 Code Review

All contributions go through code review:
- Be open to feedback
- Respond to review comments
- Make requested changes promptly
- Ask questions if unclear

## 📜 License

By contributing, you agree that your contributions will be licensed under the MIT License.

## 🌟 Recognition

Contributors will be:
- Listed in CONTRIBUTORS.md
- Mentioned in release notes
- Credited in the README

## ❓ Questions?

- Open a discussion on GitHub
- Check existing documentation
- Review closed issues and PRs

## 🚀 Priority Areas

We especially welcome contributions in:
- Cross-platform support (Linux, macOS)
- New skills and capabilities
- Performance improvements
- Better error messages
- UI/UX enhancements
- Documentation improvements
- Test coverage

## 🙏 Thank You!

Every contribution helps make JARVIS better. We appreciate your time and effort!

---

**Happy Contributing! 🤖**
