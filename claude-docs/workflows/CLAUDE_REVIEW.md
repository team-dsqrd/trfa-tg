# CLAUDE_REVIEW.md - Code Review Process

## Purpose
Code review process, PR templates, and review guidelines.

**Load with**: `CLAUDE_CORE.md` + `workflows/CLAUDE_DEVELOPMENT.md`

---

## Pull Request Process

### PR Template
```markdown
## Description
Brief description of what this PR does

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Related Issues
Fixes #123

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] Manual testing completed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-reviewed
- [ ] Documentation updated
- [ ] No new warnings
- [ ] Tests pass locally
```

### Review Checklist
```yaml
code_quality:
  - Follows naming conventions
  - No code duplication
  - Functions are focused and small
  - Complex logic is commented
  - Error handling is robust

functionality:
  - Works as intended
  - Edge cases handled
  - No obvious bugs
  - Meets acceptance criteria

testing:
  - Adequate test coverage
  - Tests are meaningful
  - Tests pass

security:
  - No security vulnerabilities
  - Input validation present
  - No hardcoded secrets
  - Authentication/authorization correct

performance:
  - No obvious bottlenecks
  - Database queries optimized
  - Appropriate caching

maintainability:
  - Code is readable
  - Changes are logical
  - Documentation updated
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_DEVELOPMENT.md, CLAUDE_STANDARDS.md

