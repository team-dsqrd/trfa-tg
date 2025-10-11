# CLAUDE_DEVELOPMENT.md - Development Workflow

## Purpose
Feature development workflow, branching strategy, and coding practices.

**Load with**: `CLAUDE_CORE.md`

---

## Feature Development Workflow

### 1. Planning Phase
```yaml
planning:
  steps:
    1_requirements: "Review user story and acceptance criteria"
    2_technical_design: "Create technical design document"
    3_task_breakdown: "Break into implementable tasks"
    4_estimation: "Estimate effort and complexity"
    5_approval: "Get stakeholder sign-off"
  
  outputs:
    - Technical design doc
    - Task list in project management tool
    - Acceptance criteria documented
```

### 2. Implementation Phase
```bash
# Create feature branch
git checkout main
git pull origin main
git checkout -b feature/user-authentication

# Make changes with small, logical commits
git add .
git commit -m "feat(auth): add login form component"
git commit -m "feat(auth): implement JWT authentication"
git commit -m "test(auth): add login integration tests"

# Keep branch up-to-date
git fetch origin
git rebase origin/main

# Push for review
git push origin feature/user-authentication
```

### 3. Testing Phase
```yaml
testing:
  unit_tests:
    - Write tests alongside code
    - Aim for ≥85% coverage
    - Test edge cases
  
  integration_tests:
    - Test component interactions
    - Test API endpoints
    - Verify database operations
  
  manual_testing:
    - Test in development environment
    - Verify all acceptance criteria
    - Check responsive design
```

### 4. Review Phase
See [`CLAUDE_REVIEW.md`](./CLAUDE_REVIEW.md)

### 5. Deployment Phase
See [`CLAUDE_DEPLOYMENT.md`](./CLAUDE_DEPLOYMENT.md)

---

## Branching Strategy

### Git Flow
```
main (production)
  ├── develop (integration)
  │   ├── feature/new-feature
  │   ├── feature/another-feature
  │   └── bugfix/fix-issue
  ├── hotfix/critical-bug
  └── release/v1.2.0
```

### Branch Naming
```bash
feature/short-description    # New features
bugfix/issue-description     # Bug fixes
hotfix/critical-issue        # Production hotfixes
release/v1.2.0               # Release preparation
refactor/component-name      # Code refactoring
docs/update-readme           # Documentation updates
```

### Commit Message Convention
```bash
# Format: type(scope): subject

feat: New feature
fix: Bug fix
docs: Documentation changes
style: Code formatting
refactor: Code refactoring
test: Adding/updating tests
chore: Maintenance tasks
perf: Performance improvements

# Examples
feat(auth): add OAuth2 login support
fix(api): resolve null pointer in user service
docs(readme): update installation instructions
test(users): add integration tests for user CRUD
```

---

## Code Review Checklist

### Before Requesting Review
- [ ] Code compiles/runs without errors
- [ ] All tests pass
- [ ] Code follows style guidelines
- [ ] No debugging code left in
- [ ] Documentation updated
- [ ] Self-reviewed changes
- [ ] Rebased on main branch

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_REVIEW.md, CLAUDE_DEPLOYMENT.md

