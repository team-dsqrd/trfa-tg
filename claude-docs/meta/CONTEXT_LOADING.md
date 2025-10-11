# CONTEXT_LOADING.md - Context Loading Decision Logic

## Purpose
Detailed decision tree and logic for selecting which documentation files to load based on current task.

---

## Core Loading Strategy

### Always Load
```yaml
mandatory:
  - claude-docs/CLAUDE_CORE.md
reason: "Contains universal principles applicable to all tasks"
```

### Task-Based Loading

#### Backend Development
```yaml
task: "Backend API, Database, Business Logic"
load:
  primary:
    - claude-docs/domain/CLAUDE_BACKEND.md
  secondary:
    - claude-docs/domain/CLAUDE_API.md
    - claude-docs/cross-cutting/CLAUDE_SECURITY.md
  optional:
    - claude-docs/domain/CLAUDE_DATA.md (if database work)
    - claude-docs/domain/CLAUDE_TESTING.md (if writing tests)
```

#### Frontend Development
```yaml
task: "UI Components, Client Logic, Styling"
load:
  primary:
    - claude-docs/domain/CLAUDE_FRONTEND.md
  secondary:
    - claude-docs/design/CLAUDE_DESIGN_SYSTEM.md
    - claude-docs/design/CLAUDE_ACCESSIBILITY.md
  optional:
    - claude-docs/design/CLAUDE_VISUAL_QA.md (for review)
    - claude-docs/domain/CLAUDE_TESTING.md (if writing tests)
```

#### Full-Stack Feature
```yaml
task: "Complete feature spanning frontend and backend"
load:
  primary:
    - claude-docs/domain/CLAUDE_BACKEND.md
    - claude-docs/domain/CLAUDE_FRONTEND.md
    - claude-docs/domain/CLAUDE_API.md
  secondary:
    - claude-docs/design/CLAUDE_DESIGN_SYSTEM.md
    - claude-docs/cross-cutting/CLAUDE_SECURITY.md
    - claude-docs/cross-cutting/CLAUDE_PATTERNS.md
```

#### Infrastructure/DevOps
```yaml
task: "CI/CD, Deployment, Infrastructure"
load:
  primary:
    - claude-docs/domain/CLAUDE_DEVOPS.md
  secondary:
    - claude-docs/cross-cutting/CLAUDE_SECURITY.md
    - claude-docs/cross-cutting/CLAUDE_MONITORING.md
  optional:
    - claude-docs/workflows/CLAUDE_DEPLOYMENT.md
```

#### ML/Data Science
```yaml
task: "Machine Learning, Data Pipelines"
load:
  primary:
    - claude-docs/domain/CLAUDE_ML.md
    - claude-docs/domain/CLAUDE_DATA.md
  secondary:
    - claude-docs/domain/CLAUDE_DEVOPS.md (for deployment)
  optional:
    - claude-docs/domain/CLAUDE_BACKEND.md (for APIs)
```

---

## File Type-Based Loading

```yaml
file_patterns:
  "*.test.ts|*.spec.ts":
    - claude-docs/domain/CLAUDE_TESTING.md
  
  "*.tsx|*.jsx|*.vue":
    - claude-docs/domain/CLAUDE_FRONTEND.md
    - claude-docs/design/CLAUDE_DESIGN_SYSTEM.md
  
  "**/api/**/*.ts|**/routes/**/*.ts":
    - claude-docs/domain/CLAUDE_BACKEND.md
    - claude-docs/domain/CLAUDE_API.md
  
  "Dockerfile|docker-compose.yml":
    - claude-docs/domain/CLAUDE_DEVOPS.md
  
  "**/k8s/**/*.yaml|**/terraform/**/*.tf":
    - claude-docs/domain/CLAUDE_DEVOPS.md
    - claude-docs/cross-cutting/CLAUDE_MONITORING.md
  
  "**/migrations/**/*.sql":
    - claude-docs/domain/CLAUDE_DATA.md
    - claude-docs/domain/CLAUDE_BACKEND.md
  
  "**/models/**/*.py|**/training/**/*.py":
    - claude-docs/domain/CLAUDE_ML.md
    - claude-docs/domain/CLAUDE_DATA.md
```

---

## Workflow-Based Loading

```yaml
workflows:
  "New Feature":
    - claude-docs/workflows/CLAUDE_DEVELOPMENT.md
    - Relevant domain file(s)
    - claude-docs/cross-cutting/CLAUDE_PATTERNS.md
  
  "Code Review":
    - claude-docs/workflows/CLAUDE_REVIEW.md
    - claude-docs/cross-cutting/CLAUDE_STANDARDS.md
    - Relevant domain file(s)
  
  "Bug Fix":
    - Relevant domain file(s)
    - claude-docs/cross-cutting/CLAUDE_PATTERNS.md
    - claude-docs/domain/CLAUDE_TESTING.md
  
  "Deployment":
    - claude-docs/workflows/CLAUDE_DEPLOYMENT.md
    - claude-docs/domain/CLAUDE_DEVOPS.md
  
  "Incident Response":
    - claude-docs/workflows/CLAUDE_INCIDENT.md
    - claude-docs/cross-cutting/CLAUDE_MONITORING.md
  
  "Security Audit":
    - claude-docs/cross-cutting/CLAUDE_SECURITY.md
    - All relevant domain files
  
  "Performance Optimization":
    - claude-docs/cross-cutting/CLAUDE_MONITORING.md
    - Relevant domain file(s)
```

---

## Context Optimization Tips

### Minimize Context
```yaml
goal: "Load only what's needed for current task"
strategy:
  1. Start with CLAUDE_CORE.md
  2. Add primary domain file
  3. Add secondary files only if needed
  4. Avoid loading entire documentation set
```

### Typical Combinations

**Small Task** (1-2 files):
```
CLAUDE_CORE.md + CLAUDE_BACKEND.md
~10K tokens
```

**Medium Task** (3-4 files):
```
CLAUDE_CORE.md + CLAUDE_FRONTEND.md + CLAUDE_DESIGN_SYSTEM.md + CLAUDE_ACCESSIBILITY.md
~20K tokens
```

**Large Task** (5-6 files):
```
CLAUDE_CORE.md + CLAUDE_BACKEND.md + CLAUDE_FRONTEND.md + CLAUDE_API.md + CLAUDE_SECURITY.md + CLAUDE_PATTERNS.md
~30K tokens
```

---

## Implementation Example

### Automated Context Loader
```typescript
function loadContext(task: Task): string[] {
  const files = ['claude-docs/CLAUDE_CORE.md'];
  
  // Domain files
  if (task.involves('backend')) files.push('claude-docs/domain/CLAUDE_BACKEND.md');
  if (task.involves('frontend')) files.push('claude-docs/domain/CLAUDE_FRONTEND.md');
  if (task.involves('api')) files.push('claude-docs/domain/CLAUDE_API.md');
  if (task.involves('ml')) files.push('claude-docs/domain/CLAUDE_ML.md');
  if (task.involves('data')) files.push('claude-docs/domain/CLAUDE_DATA.md');
  if (task.involves('devops')) files.push('claude-docs/domain/CLAUDE_DEVOPS.md');
  
  // Cross-cutting
  if (task.needsSecurity()) files.push('claude-docs/cross-cutting/CLAUDE_SECURITY.md');
  if (task.isNewFeature()) files.push('claude-docs/cross-cutting/CLAUDE_PATTERNS.md');
  
  // Design
  if (task.hasUIChanges()) {
    files.push('claude-docs/design/CLAUDE_DESIGN_SYSTEM.md');
    files.push('claude-docs/design/CLAUDE_ACCESSIBILITY.md');
  }
  
  return files;
}
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE.md, ARCHITECTURE.md

