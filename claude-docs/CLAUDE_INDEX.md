# CLAUDE Documentation Index

## Overview
Complete map of the modular Claude documentation system for AI-assisted development.

## Quick Navigation

### 🎯 Start Here
- [`CLAUDE.md`](./CLAUDE.md) - Master router and context loading guide
- [`CLAUDE_CORE.md`](./CLAUDE_CORE.md) - Universal development principles

---

## 📁 Domain-Specific Documentation

### Backend Development
**File**: [`domain/CLAUDE_BACKEND.md`](./domain/CLAUDE_BACKEND.md)  
**Scope**: API design, database architecture, business logic, server-side development  
**Use When**: Building APIs, database schemas, microservices, authentication systems

### Frontend Development
**File**: [`domain/CLAUDE_FRONTEND.md`](./domain/CLAUDE_FRONTEND.md)  
**Scope**: UI components, state management, routing, responsive design  
**Use When**: Building user interfaces, implementing client-side logic, styling

### API Layer
**File**: [`domain/CLAUDE_API.md`](./domain/CLAUDE_API.md)  
**Scope**: REST/GraphQL design, versioning, documentation, rate limiting  
**Use When**: Designing APIs, writing API docs, implementing versioning strategies

### Machine Learning
**File**: [`domain/CLAUDE_ML.md`](./domain/CLAUDE_ML.md)  
**Scope**: Model training, deployment, monitoring, feature engineering  
**Use When**: Building ML features, training models, deploying ML systems

### Data Pipelines
**File**: [`domain/CLAUDE_DATA.md`](./domain/CLAUDE_DATA.md)  
**Scope**: ETL/ELT, data quality, streaming, batch processing  
**Use When**: Building data pipelines, implementing data validation, designing data warehouses

### DevOps & Infrastructure
**File**: [`domain/CLAUDE_DEVOPS.md`](./domain/CLAUDE_DEVOPS.md)  
**Scope**: CI/CD, containerization, IaC, monitoring, deployment  
**Use When**: Setting up infrastructure, configuring CI/CD, managing deployments

### Testing & Quality Assurance
**File**: [`domain/CLAUDE_TESTING.md`](./domain/CLAUDE_TESTING.md)  
**Scope**: Unit, integration, E2E, performance, security testing  
**Use When**: Writing tests, setting up test automation, implementing QA processes

---

## 🔄 Cross-Cutting Concerns

### Security
**File**: [`cross-cutting/CLAUDE_SECURITY.md`](./cross-cutting/CLAUDE_SECURITY.md)  
**Scope**: Zero Trust, vulnerability scanning, compliance, secure coding  
**Use When**: Implementing security features, security reviews, compliance requirements

### Design Patterns
**File**: [`cross-cutting/CLAUDE_PATTERNS.md`](./cross-cutting/CLAUDE_PATTERNS.md)  
**Scope**: Common patterns, anti-patterns, architectural patterns  
**Use When**: Solving common problems, avoiding known pitfalls, architectural decisions

### Coding Standards
**File**: [`cross-cutting/CLAUDE_STANDARDS.md`](./cross-cutting/CLAUDE_STANDARDS.md)  
**Scope**: Naming conventions, code style, file organization  
**Use When**: Setting up new projects, code reviews, maintaining consistency

### AI Agent Orchestration
**File**: [`cross-cutting/CLAUDE_AGENTS.md`](./cross-cutting/CLAUDE_AGENTS.md)  
**Scope**: Agent architecture, coordination, automation workflows  
**Use When**: Setting up automated QA, implementing agent systems, workflow automation

### Observability & Monitoring
**File**: [`cross-cutting/CLAUDE_MONITORING.md`](./cross-cutting/CLAUDE_MONITORING.md)  
**Scope**: Metrics, logging, tracing, alerting, dashboards  
**Use When**: Setting up monitoring, implementing observability, troubleshooting production

---

## 🎨 Design & UX

### Design System
**File**: [`design/CLAUDE_DESIGN_SYSTEM.md`](./design/CLAUDE_DESIGN_SYSTEM.md)  
**Scope**: Design tokens, component library, design principles  
**Use When**: Building design systems, implementing UI components, ensuring consistency

### Visual QA
**File**: [`design/CLAUDE_VISUAL_QA.md`](./design/CLAUDE_VISUAL_QA.md)  
**Scope**: Visual testing, design review, UI validation  
**Use When**: Reviewing UI changes, implementing visual regression tests

### Accessibility
**File**: [`design/CLAUDE_ACCESSIBILITY.md`](./design/CLAUDE_ACCESSIBILITY.md)  
**Scope**: WCAG compliance, ARIA, keyboard navigation  
**Use When**: Ensuring accessibility, implementing inclusive design

---

## 🔄 Workflow & Process

### Development Workflow
**File**: [`workflows/CLAUDE_DEVELOPMENT.md`](./workflows/CLAUDE_DEVELOPMENT.md)  
**Scope**: Feature development, branching strategy, commit conventions  
**Use When**: Starting new features, following development process

### Code Review
**File**: [`workflows/CLAUDE_REVIEW.md`](./workflows/CLAUDE_REVIEW.md)  
**Scope**: PR process, review checklist, approval criteria  
**Use When**: Creating PRs, reviewing code, ensuring quality gates

### Deployment
**File**: [`workflows/CLAUDE_DEPLOYMENT.md`](./workflows/CLAUDE_DEPLOYMENT.md)  
**Scope**: Release process, rollback procedures, deployment monitoring  
**Use When**: Deploying to production, managing releases, handling rollbacks

### Incident Response
**File**: [`workflows/CLAUDE_INCIDENT.md`](./workflows/CLAUDE_INCIDENT.md)  
**Scope**: Incident management, postmortems, on-call procedures  
**Use When**: Responding to incidents, conducting postmortems

---

## 🔧 Tool Integration

### Cursor IDE
- **Rules**: [`integration/cursor/.cursorrules`](./integration/cursor/.cursorrules)
- **Templates**: [`integration/cursor/templates/`](./integration/cursor/templates/)

### Airtable
- **Schema**: [`integration/airtable/schema.json`](./integration/airtable/schema.json)
- **Automations**: [`integration/airtable/automations.yaml`](./integration/airtable/automations.yaml)

### Git
- **Hooks**: [`integration/git/hooks/`](./integration/git/hooks/)
- **Templates**: [`integration/git/templates/`](./integration/git/templates/)

---

## 📚 Meta Documentation

### Architecture
**File**: [`meta/ARCHITECTURE.md`](./meta/ARCHITECTURE.md)  
**Purpose**: System design and architectural decisions

### Context Loading
**File**: [`meta/CONTEXT_LOADING.md`](./meta/CONTEXT_LOADING.md)  
**Purpose**: Detailed logic for file selection and context optimization

### Migration Guide
**File**: [`meta/MIGRATION_GUIDE.md`](./meta/MIGRATION_GUIDE.md)  
**Purpose**: Transitioning from monolithic to modular documentation

### Maintenance
**File**: [`meta/MAINTENANCE.md`](./meta/MAINTENANCE.md)  
**Purpose**: Update procedures and versioning guidelines

### Best Practices
**File**: [`meta/BEST_PRACTICES.md`](./meta/BEST_PRACTICES.md)  
**Purpose**: Consolidated recommendations from Anthropic and community

---

## 🎯 Common Use Cases

| Task | Required Files |
|------|---------------|
| **New Full-Stack Feature** | CLAUDE_CORE + BACKEND + FRONTEND + API + PATTERNS |
| **Infrastructure Setup** | CLAUDE_CORE + DEVOPS + SECURITY + MONITORING |
| **API Development** | CLAUDE_CORE + BACKEND + API + SECURITY + TESTING |
| **UI Component** | CLAUDE_CORE + FRONTEND + DESIGN_SYSTEM + ACCESSIBILITY |
| **Data Pipeline** | CLAUDE_CORE + DATA + BACKEND + MONITORING |
| **ML Feature** | CLAUDE_CORE + ML + DATA + DEVOPS |
| **Security Audit** | SECURITY + BACKEND + API + DEVOPS |
| **Performance Optimization** | MONITORING + BACKEND + FRONTEND + DEVOPS |
| **Code Review** | REVIEW + PATTERNS + STANDARDS |
| **Incident Response** | INCIDENT + MONITORING + DEVOPS |

---

**Version**: 2.0.0  
**Total Files**: 27  
**Last Updated**: 2025-01-07

