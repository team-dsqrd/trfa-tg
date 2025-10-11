# MIGRATION_GUIDE.md - Transition to Modular Documentation

## Purpose
Step-by-step guide for transitioning from monolithic to modular CLAUDE documentation system.

---

## Pre-Migration Checklist

- [ ] Review current monolithic CLAUDE.md
- [ ] Identify project-specific content
- [ ] Back up existing documentation
- [ ] Communicate changes to team
- [ ] Schedule migration window

---

## Migration Steps

### Step 1: Setup New Structure
```bash
# Clone documentation repository
cd /path/to/project

# Create claude-docs folder
mkdir -p claude-docs/{domain,cross-cutting,design,workflows,integration/{cursor/templates,airtable,git/{hooks,templates}},meta}

# Verify structure
tree claude-docs
```

### Step 2: Extract Core Content
```bash
# Copy monolithic file for reference
cp CLAUDE.md claude-docs/.CLAUDE_OLD.md

# Extract core principles → CLAUDE_CORE.md
# Extract domain-specific → domain/*.md
# Extract cross-cutting → cross-cutting/*.md
```

### Step 3: Remove Project-Specific References
```yaml
find_and_replace:
  - Find: "ProjectName"
    Replace: "your-project"
  
  - Find: "specific-integration"
    Replace: "integration-service"
  
  - Find: "hardcoded values"
    Replace: "configuration variables"
```

### Step 4: Update File References
```bash
# Update imports and references in code
find . -type f -name "*.ts" -o -name "*.js" | xargs sed -i 's/CLAUDE.md/claude-docs\/CLAUDE.md/g'

# Update documentation links
find . -type f -name "*.md" | xargs sed -i 's/\](CLAUDE.md)/\](claude-docs\/CLAUDE.md)/g'
```

### Step 5: Configure Tools

#### Cursor IDE
```bash
# Copy .cursorrules to project root
cp claude-docs/integration/cursor/.cursorrules ./.cursorrules

# Test auto-loading
# Open file and verify correct docs load
```

#### Git Hooks
```bash
# Install hooks
cp claude-docs/integration/git/hooks/* .git/hooks/
chmod +x .git/hooks/*

# Test hooks
git add .
git commit -m "test: verify pre-commit hooks"
```

#### Airtable (Optional)
```bash
# Import schema
# 1. Create new Airtable base
# 2. Import schema from claude-docs/integration/airtable/schema.json
# 3. Configure automations from automations.yaml
```

### Step 6: Team Training
```yaml
training_session:
  duration: 1 hour
  topics:
    - New structure overview
    - How to find relevant docs
    - Context loading strategy
    - Contributing guidelines
  
  resources:
    - CLAUDE_INDEX.md walkthrough
    - Live demo of loading context
    - Q&A session
```

### Step 7: Gradual Rollout
```yaml
phases:
  week_1:
    - Deploy to development
    - Gather initial feedback
    - Fix issues
  
  week_2:
    - Deploy to staging
    - Train remaining team members
    - Update processes
  
  week_3:
    - Deploy to production
    - Monitor usage
    - Collect feedback
```

---

## Validation

### Test Context Loading
```typescript
// Test 1: Backend development
// Should load: CORE + BACKEND + API
// Verify appropriate files loaded

// Test 2: Frontend development
// Should load: CORE + FRONTEND + DESIGN_SYSTEM
// Verify appropriate files loaded

// Test 3: Full-stack feature
// Should load: CORE + BACKEND + FRONTEND + API
// Verify appropriate files loaded
```

### Measure Success
```yaml
metrics:
  before:
    context_size: ~50K tokens
    file_count: 1
    update_frequency: Low (conflicts)
  
  after:
    context_size: ~15K tokens (70% reduction)
    file_count: 27
    update_frequency: High (no conflicts)
  
  improvements:
    - Faster AI responses
    - Better code suggestions
    - Easier maintenance
    - Better team collaboration
```

---

## Rollback Plan

If issues occur:

```bash
# 1. Restore old CLAUDE.md
cp claude-docs/.CLAUDE_OLD.md CLAUDE.md

# 2. Update references
find . -type f \( -name "*.ts" -o -name "*.js" \) | xargs sed -i 's/claude-docs\/CLAUDE.md/CLAUDE.md/g'

# 3. Remove new structure
rm -rf claude-docs

# 4. Notify team
echo "Rolled back to monolithic documentation"
```

---

## Post-Migration

### Week 1
- [ ] Monitor usage patterns
- [ ] Collect feedback
- [ ] Address issues
- [ ] Update documentation as needed

### Month 1
- [ ] Review metrics
- [ ] Optimize context loading
- [ ] Add missing content
- [ ] Refine structure

### Quarterly
- [ ] Team retrospective
- [ ] Update best practices
- [ ] Plan improvements
- [ ] Share learnings

---

## Common Issues & Solutions

### Issue: Too much context loaded
**Solution**: Review CONTEXT_LOADING.md and refine selection logic

### Issue: Missing documentation
**Solution**: Identify gaps and create focused files

### Issue: Conflicting information
**Solution**: Establish single source of truth for each topic

### Issue: Team resistance
**Solution**: Show benefits with examples, provide training

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Support**: See MAINTENANCE.md for update procedures

