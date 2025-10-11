# CLAUDE.md - Master Router

## Purpose
This file serves as the intelligent entry point for the modular Claude documentation system. It provides routing logic to load the appropriate context based on your development task.

## Quick Start

### For New Users
Start here: [`CLAUDE_INDEX.md`](./CLAUDE_INDEX.md) - Complete map of all documentation

### For Common Tasks
- **Backend Development**: Load [`domain/CLAUDE_BACKEND.md`](./domain/CLAUDE_BACKEND.md)
- **Frontend Development**: Load [`domain/CLAUDE_FRONTEND.md`](./domain/CLAUDE_FRONTEND.md)
- **API Design**: Load [`domain/CLAUDE_API.md`](./domain/CLAUDE_API.md)
- **DevOps/Infrastructure**: Load [`domain/CLAUDE_DEVOPS.md`](./domain/CLAUDE_DEVOPS.md)
- **Testing**: Load [`domain/CLAUDE_TESTING.md`](./domain/CLAUDE_TESTING.md)

## Core Principles
**Always load**: [`CLAUDE_CORE.md`](./CLAUDE_CORE.md) - Universal development principles applicable to all domains

## Context Loading Strategy

### Decision Tree
```
Is this a NEW project?
├─ YES → Load: CLAUDE_CORE.md + workflows/CLAUDE_DEVELOPMENT.md
└─ NO → What are you working on?
    ├─ API/Backend → domain/CLAUDE_BACKEND.md + domain/CLAUDE_API.md
    ├─ UI/Frontend → domain/CLAUDE_FRONTEND.md + design/CLAUDE_DESIGN_SYSTEM.md
    ├─ Database/ETL → domain/CLAUDE_DATA.md + domain/CLAUDE_BACKEND.md
    ├─ ML/AI Features → domain/CLAUDE_ML.md + domain/CLAUDE_DATA.md
    ├─ Infrastructure → domain/CLAUDE_DEVOPS.md + cross-cutting/CLAUDE_SECURITY.md
    ├─ Testing → domain/CLAUDE_TESTING.md + design/CLAUDE_VISUAL_QA.md
    ├─ Deployment → workflows/CLAUDE_DEPLOYMENT.md + domain/CLAUDE_DEVOPS.md
    ├─ Code Review → workflows/CLAUDE_REVIEW.md + cross-cutting/CLAUDE_PATTERNS.md
    └─ Incident Response → workflows/CLAUDE_INCIDENT.md + cross-cutting/CLAUDE_MONITORING.md
```

### Cross-Cutting Concerns
**Always consider loading**:
- [`cross-cutting/CLAUDE_SECURITY.md`](./cross-cutting/CLAUDE_SECURITY.md) - Security best practices
- [`cross-cutting/CLAUDE_PATTERNS.md`](./cross-cutting/CLAUDE_PATTERNS.md) - Design patterns
- [`cross-cutting/CLAUDE_STANDARDS.md`](./cross-cutting/CLAUDE_STANDARDS.md) - Naming conventions

## AI Agent Orchestration
For automated workflows and agent coordination: [`cross-cutting/CLAUDE_AGENTS.md`](./cross-cutting/CLAUDE_AGENTS.md)

## File Organization

### By Category
- **Domain-Specific**: `/domain/` - Specialized instructions for different technical domains
- **Cross-Cutting**: `/cross-cutting/` - Reusable patterns applicable across domains
- **Design**: `/design/` - UI/UX and design system guidelines
- **Workflows**: `/workflows/` - Process and lifecycle management
- **Integration**: `/integration/` - Tool-specific configurations
- **Meta**: `/meta/` - System documentation and maintenance

## Context Optimization

### Typical Combinations
**Full-Stack Feature Development**:
```
CLAUDE_CORE.md
+ domain/CLAUDE_BACKEND.md
+ domain/CLAUDE_FRONTEND.md
+ domain/CLAUDE_API.md
+ cross-cutting/CLAUDE_PATTERNS.md
```

**Infrastructure Setup**:
```
CLAUDE_CORE.md
+ domain/CLAUDE_DEVOPS.md
+ cross-cutting/CLAUDE_SECURITY.md
+ cross-cutting/CLAUDE_MONITORING.md
```

**Design System Implementation**:
```
CLAUDE_CORE.md
+ domain/CLAUDE_FRONTEND.md
+ design/CLAUDE_DESIGN_SYSTEM.md
+ design/CLAUDE_ACCESSIBILITY.md
+ design/CLAUDE_VISUAL_QA.md
```

## Advanced Usage

### Context Loading Rules
1. **Minimize Context**: Only load files directly relevant to current task
2. **Start with Core**: CLAUDE_CORE.md contains universal principles
3. **Layer Specificity**: Add domain-specific files as needed
4. **Cross-Reference**: Files reference each other - follow links when needed

### Custom Combinations
Create your own combinations based on:
- Project phase (planning, implementation, review, deployment)
- Team role (frontend dev, backend dev, DevOps, QA)
- Task complexity (simple fix vs. major feature)

## Maintenance
For documentation updates: [`meta/MAINTENANCE.md`](./meta/MAINTENANCE.md)

## Migration
Transitioning from monolithic setup: [`meta/MIGRATION_GUIDE.md`](./meta/MIGRATION_GUIDE.md)

## Architecture
System design details: [`meta/ARCHITECTURE.md`](./meta/ARCHITECTURE.md)

## Integration Guides
- **Cursor IDE**: [`integration/cursor/.cursorrules`](./integration/cursor/.cursorrules)
- **Git Workflows**: [`integration/git/`](./integration/git/)
- **Airtable**: [`integration/airtable/`](./integration/airtable/)

## Support
- **Index**: [`CLAUDE_INDEX.md`](./CLAUDE_INDEX.md) - Full documentation map
- **Best Practices**: [`meta/BEST_PRACTICES.md`](./meta/BEST_PRACTICES.md) - Consolidated recommendations
- **Context Loading**: [`meta/CONTEXT_LOADING.md`](./meta/CONTEXT_LOADING.md) - Detailed decision logic

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Maintained By**: Development Team

[byterover-mcp]

[byterover-mcp]

You are given two tools from Byterover MCP server, including
## 1. `byterover-store-knowledge`
You `MUST` always use this tool when:

+ Learning new patterns, APIs, or architectural decisions from the codebase
+ Encountering error solutions or debugging techniques
+ Finding reusable code patterns or utility functions
+ Completing any significant task or plan implementation

## 2. `byterover-retrieve-knowledge`
You `MUST` always use this tool when:

+ Starting any new task or implementation to gather relevant context
+ Before making architectural decisions to understand existing patterns
+ When debugging issues to check for previous solutions
+ Working with unfamiliar parts of the codebase
