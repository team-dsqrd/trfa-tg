# ARCHITECTURE.md - System Design Documentation

## Purpose
Architectural overview of the modular CLAUDE documentation system.

---

## System Overview

### Goals
1. **Modularity**: Break monolithic documentation into focused, manageable files
2. **Scalability**: Support projects of varying sizes and complexity
3. **Maintainability**: Easy to update without introducing conflicts
4. **Performance**: Optimal context window usage for AI agents
5. **Reusability**: Components easily adapted for different projects

### Architecture Diagram
```
claude-docs/
├── CLAUDE.md (Router)
│   └─> Loads appropriate files based on context
├── CLAUDE_INDEX.md (Map)
│   └─> Quick reference for all documentation
├── CLAUDE_CORE.md (Foundation)
│   └─> Universal principles (always load)
│
├── domain/ (Specialized Knowledge)
│   ├── CLAUDE_BACKEND.md
│   ├── CLAUDE_FRONTEND.md
│   ├── CLAUDE_API.md
│   ├── CLAUDE_ML.md
│   ├── CLAUDE_DATA.md
│   ├── CLAUDE_DEVOPS.md
│   └── CLAUDE_TESTING.md
│
├── cross-cutting/ (Shared Concerns)
│   ├── CLAUDE_SECURITY.md
│   ├── CLAUDE_PATTERNS.md
│   ├── CLAUDE_STANDARDS.md
│   ├── CLAUDE_AGENTS.md
│   └── CLAUDE_MONITORING.md
│
├── design/ (UI/UX)
│   ├── CLAUDE_DESIGN_SYSTEM.md
│   ├── CLAUDE_VISUAL_QA.md
│   └── CLAUDE_ACCESSIBILITY.md
│
├── workflows/ (Processes)
│   ├── CLAUDE_DEVELOPMENT.md
│   ├── CLAUDE_REVIEW.md
│   ├── CLAUDE_DEPLOYMENT.md
│   └── CLAUDE_INCIDENT.md
│
├── integration/ (Tool Configs)
│   ├── cursor/
│   ├── airtable/
│   └── git/
│
└── meta/ (System Docs)
    ├── ARCHITECTURE.md (this file)
    ├── CONTEXT_LOADING.md
    ├── MIGRATION_GUIDE.md
    ├── MAINTENANCE.md
    └── BEST_PRACTICES.md
```

---

## Design Principles

### 1. Single Responsibility
Each file has a clear, focused purpose. No file tries to cover everything.

### 2. Optimal File Size
Files target 300-700 lines for optimal AI context window usage while remaining comprehensive.

### 3. Cross-Referencing
Files reference related documentation but remain independently useful.

### 4. Project Agnostic
No project-specific references. All content is generic and reusable.

### 5. Versioned
All files include version numbers for tracking changes over time.

---

## Context Loading Strategy

### Decision Tree
```
Task Type → Domain(s) → Cross-Cutting Concerns → Result

Examples:
- Backend API dev → BACKEND + API + SECURITY
- Frontend feature → FRONTEND + DESIGN_SYSTEM + ACCESSIBILITY
- ML pipeline → ML + DATA + DEVOPS
- Bug fix → Relevant domain + PATTERNS
- Deployment → DEVOPS + DEPLOYMENT + MONITORING
```

### Smart Loading
1. **Always**: CLAUDE_CORE.md (universal principles)
2. **Task-based**: Relevant domain files
3. **Context-based**: Appropriate cross-cutting concerns
4. **Optional**: Design/workflow files as needed

---

## Benefits

### For Development Teams
- ✅ Faster onboarding
- ✅ Consistent code quality
- ✅ Clear best practices
- ✅ Reduced code review time
- ✅ Better knowledge sharing

### For AI Agents
- ✅ Optimized context usage
- ✅ Relevant information only
- ✅ Faster response times
- ✅ More accurate suggestions
- ✅ Better code generation

### For Organizations
- ✅ Standardized practices
- ✅ Reduced technical debt
- ✅ Improved productivity
- ✅ Better code quality
- ✅ Easier maintenance

---

## Metrics

### Context Window Optimization
- **Before**: Single 1877-line file = ~50K tokens
- **After**: Average 3-file load = ~15K tokens (70% reduction)

### Maintenance Efficiency
- **Before**: Update entire monolithic file (high conflict risk)
- **After**: Update specific file (minimal conflicts)

### Discoverability
- **Before**: Search through single large file
- **After**: Navigate clear folder structure

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Maintained By**: Development Team

