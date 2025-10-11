# CLAUDE_VISUAL_QA.md - Visual Testing & QA

## Purpose
Guidelines for visual testing, design review, and UI quality assurance.

**Load with**: `CLAUDE_CORE.md` + `design/CLAUDE_DESIGN_SYSTEM.md`

---

## Visual Testing Strategy

### Automated Visual Regression
```typescript
// playwright.config.ts
import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests/visual',
  use: {
    screenshot: 'only-on-failure',
    video: 'retain-on-failure'
  },
  projects: [
    {
      name: 'Desktop Chrome',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } }
    },
    {
      name: 'Tablet',
      use: { ...devices['iPad Pro'], viewport: { width: 768, height: 1024 } }
    },
    {
      name: 'Mobile',
      use: { ...devices['iPhone 13'], viewport: { width: 375, height: 667 } }
    }
  ]
});

// visual.spec.ts
test('homepage visual regression', async ({ page }) => {
  await page.goto('/');
  await expect(page).toHaveScreenshot('homepage.png', {
    maxDiffPixels: 100,
    threshold: 0.2
  });
});
```

### Design Review Checklist
```yaml
design_review:
  phase_1_interaction:
    - Hover states present
    - Focus states visible
    - Active states clear
    - Disabled states distinguishable
    - Loading states implemented
    - Error states handled
  
  phase_2_responsiveness:
    - Mobile (375px): Layout adapts
    - Tablet (768px): Layout optimized
    - Desktop (1440px): Content centered
    - Touch targets: Min 44x44px
    - Text readable: Min 16px on mobile
  
  phase_3_visual_polish:
    - Alignment: Elements aligned
    - Spacing: Consistent using 8px grid
    - Typography: Hierarchy clear
    - Colors: Accessible contrast
    - Shadows: Consistent elevation
  
  phase_4_accessibility:
    - Color contrast: ≥4.5:1 for text
    - Keyboard navigation: All interactive elements
    - Screen reader: Semantic HTML, ARIA labels
    - Focus indicators: Visible on all elements
  
  phase_5_robustness:
    - Empty states: Handled gracefully
    - Error states: Clear error messages
    - Long content: Text truncation/wrapping
    - Loading states: Skeleton screens/spinners
```

---

## Component Review Template

```markdown
## Component: [Name]

### Functionality
- [ ] Works as intended
- [ ] All props functional
- [ ] Event handlers working
- [ ] State updates correctly

### Visual States
- [ ] Default state
- [ ] Hover state
- [ ] Focus state
- [ ] Active state
- [ ] Disabled state
- [ ] Loading state
- [ ] Error state

### Responsiveness
- [ ] Mobile (375px)
- [ ] Tablet (768px)
- [ ] Desktop (1440px)
- [ ] Touch targets adequate
- [ ] Text readable

### Accessibility
- [ ] Semantic HTML
- [ ] ARIA labels
- [ ] Keyboard navigable
- [ ] Screen reader tested
- [ ] Color contrast passes

### Performance
- [ ] No layout shifts
- [ ] Fast load time
- [ ] Optimized images
- [ ] Minimal re-renders

### Code Quality
- [ ] Follows naming conventions
- [ ] Reuses design tokens
- [ ] No hardcoded values
- [ ] Properly typed
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_TESTING.md, CLAUDE_ACCESSIBILITY.md

