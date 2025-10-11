# CLAUDE_ACCESSIBILITY.md - Accessibility Standards

## Purpose
WCAG 2.1 AA compliance guidelines and accessibility best practices.

**Load with**: `CLAUDE_CORE.md` + `design/CLAUDE_DESIGN_SYSTEM.md`

---

## WCAG 2.1 AA Requirements

### Perceivable
```yaml
perceivable:
  text_alternatives:
    - All images have alt text
    - Decorative images: alt=""
    - Functional images: Describe function
    - Complex images: Long descriptions
  
  time_based_media:
    - Captions for videos
    - Audio descriptions for videos
    - Transcripts available
  
  adaptable:
    - Semantic HTML (h1-h6, nav, main, etc.)
    - Logical reading order
    - Sensory characteristics not sole indicator
  
  distinguishable:
    - Color contrast ≥4.5:1 for normal text
    - Color contrast ≥3:1 for large text (18pt+)
    - Color not sole indicator
    - Text resizable to 200%
    - No images of text (exceptions: logos)
```

### Operable
```yaml
operable:
  keyboard:
    - All functionality keyboard accessible
    - No keyboard traps
    - Skip navigation links
    - Visible focus indicators
  
  timing:
    - No time limits (or adjustable)
    - Pause/stop animations
    - No auto-updating content (or pausable)
  
  seizures:
    - Nothing flashes >3 times per second
  
  navigable:
    - Page titles descriptive
    - Focus order logical
    - Link purpose clear
    - Multiple navigation methods
    - Headings and labels descriptive
```

### Implementation Examples

```typescript
// Accessible Button
<button
  type="button"
  aria-label="Close dialog"
  aria-pressed="false"
  disabled={isDisabled}
  className="button"
>
  <span aria-hidden="true">×</span>
  <span className="sr-only">Close</span>
</button>

// Accessible Form
<form>
  <label htmlFor="email">
    Email Address
    <span aria-label="required">*</span>
  </label>
  <input
    id="email"
    type="email"
    required
    aria-required="true"
    aria-invalid={hasError ? 'true' : 'false'}
    aria-describedby={hasError ? 'email-error' : 'email-help'}
  />
  {hasError && (
    <span id="email-error" role="alert">
      Please enter a valid email
    </span>
  )}
  {!hasError && (
    <span id="email-help">
      We'll never share your email
    </span>
  )}
</form>

// Accessible Modal
<div
  role="dialog"
  aria-modal="true"
  aria-labelledby="modal-title"
  aria-describedby="modal-description"
>
  <h2 id="modal-title">Confirm Action</h2>
  <p id="modal-description">
    Are you sure you want to proceed?
  </p>
  <button onClick={onConfirm}>Confirm</button>
  <button onClick={onCancel}>Cancel</button>
</div>
```

### Color Contrast Testing

```javascript
// Check contrast ratio
function getContrastRatio(foreground, background) {
  const l1 = getRelativeLuminance(foreground);
  const l2 = getRelativeLuminance(background);
  
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  
  return (lighter + 0.05) / (darker + 0.05);
}

// Minimum ratios
const WCAG_AA = {
  normal: 4.5,    // 14pt or smaller
  large: 3.0,     // 18pt+ or 14pt+ bold
  ui: 3.0         // UI components
};
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_DESIGN_SYSTEM.md, CLAUDE_FRONTEND.md

