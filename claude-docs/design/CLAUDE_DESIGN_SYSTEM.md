# CLAUDE_DESIGN_SYSTEM.md - Design System Guide

## Purpose
Comprehensive design system including design tokens, component library, and design principles.

**Load with**: `CLAUDE_CORE.md` + `domain/CLAUDE_FRONTEND.md`

---

## Design Tokens

### Color System
```scss
// colors.scss

// Brand Colors
$brand-primary: #3b82f6;
$brand-secondary: #8b5cf6;
$brand-accent: #10b981;

// Neutral Colors
$gray-50: #f9fafb;
$gray-100: #f3f4f6;
$gray-200: #e5e7eb;
$gray-300: #d1d5db;
$gray-400: #9ca3af;
$gray-500: #6b7280;
$gray-600: #4b5563;
$gray-700: #374151;
$gray-800: #1f2937;
$gray-900: #111827;

// Semantic Colors
$success: #10b981;
$warning: #f59e0b;
$error: #ef4444;
$info: #3b82f6;

// Text Colors
$text-primary: $gray-900;
$text-secondary: $gray-600;
$text-tertiary: $gray-500;
$text-disabled: $gray-400;
$text-inverse: #ffffff;

// Background Colors
$bg-primary: #ffffff;
$bg-secondary: $gray-50;
$bg-tertiary: $gray-100;
$bg-elevated: #ffffff;
$bg-overlay: rgba(0, 0, 0, 0.5);

// Border Colors
$border-default: $gray-200;
$border-focus: $brand-primary;
$border-error: $error;
$border-subtle: $gray-100;
```

### Typography
```scss
// typography.scss

// Font Families
$font-sans: 'Inter', system-ui, -apple-system, sans-serif;
$font-mono: 'JetBrains Mono', 'Fira Code', monospace;

// Font Sizes
$text-xs: 0.75rem;    // 12px
$text-sm: 0.875rem;   // 14px
$text-base: 1rem;     // 16px
$text-lg: 1.125rem;   // 18px
$text-xl: 1.25rem;    // 20px
$text-2xl: 1.5rem;    // 24px
$text-3xl: 1.875rem;  // 30px
$text-4xl: 2.25rem;   // 36px
$text-5xl: 3rem;      // 48px

// Font Weights
$font-normal: 400;
$font-medium: 500;
$font-semibold: 600;
$font-bold: 700;

// Line Heights
$leading-none: 1;
$leading-tight: 1.25;
$leading-snug: 1.375;
$leading-normal: 1.5;
$leading-relaxed: 1.625;
$leading-loose: 2;

// Letter Spacing
$tracking-tighter: -0.05em;
$tracking-tight: -0.025em;
$tracking-normal: 0;
$tracking-wide: 0.025em;
$tracking-wider: 0.05em;
```

### Spacing System
```scss
// spacing.scss (8px base unit)

$space-0: 0;
$space-px: 1px;
$space-0-5: 0.125rem;  // 2px
$space-1: 0.25rem;     // 4px
$space-1-5: 0.375rem;  // 6px
$space-2: 0.5rem;      // 8px
$space-2-5: 0.625rem;  // 10px
$space-3: 0.75rem;     // 12px
$space-4: 1rem;        // 16px
$space-5: 1.25rem;     // 20px
$space-6: 1.5rem;      // 24px
$space-8: 2rem;        // 32px
$space-10: 2.5rem;     // 40px
$space-12: 3rem;       // 48px
$space-16: 4rem;       // 64px
$space-20: 5rem;       // 80px
$space-24: 6rem;       // 96px
```

### Shadows & Elevation
```scss
// shadows.scss

$shadow-xs: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
$shadow-sm: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
$shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
$shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
$shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
$shadow-2xl: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
$shadow-inner: inset 0 2px 4px 0 rgba(0, 0, 0, 0.06);
```

### Border Radius
```scss
// border-radius.scss

$radius-none: 0;
$radius-sm: 0.125rem;    // 2px
$radius-base: 0.25rem;   // 4px
$radius-md: 0.375rem;    // 6px
$radius-lg: 0.5rem;      // 8px
$radius-xl: 0.75rem;     // 12px
$radius-2xl: 1rem;       // 16px
$radius-full: 9999px;    // Fully rounded
```

---

## Component Library

### Button Component
```typescript
// button.component.ts
import { Component, Input, Output, EventEmitter } from '@angular/core';

type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'destructive' | 'link';
type ButtonSize = 'sm' | 'md' | 'lg';

@Component({
  selector: 'app-button',
  template: `
    <button
      [class]="buttonClasses"
      [disabled]="disabled || loading"
      [type]="type"
      (click)="handleClick($event)"
    >
      <span *ngIf="loading" class="button-spinner"></span>
      <span [class.button-content-loading]="loading">
        <ng-content></ng-content>
      </span>
    </button>
  `,
  styles: [`
    .button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      border-radius: 0.375rem;
      font-weight: 500;
      transition: all 150ms ease;
      cursor: pointer;
      
      &:disabled {
        opacity: 0.5;
        cursor: not-allowed;
      }
      
      &:focus-visible {
        outline: 2px solid var(--color-primary);
        outline-offset: 2px;
      }
    }
    
    // Variants
    .button-primary {
      background: var(--color-primary);
      color: white;
      border: none;
      
      &:hover:not(:disabled) {
        background: var(--color-primary-dark);
      }
    }
    
    .button-secondary {
      background: transparent;
      color: var(--color-primary);
      border: 1px solid var(--color-primary);
      
      &:hover:not(:disabled) {
        background: var(--color-primary-light);
      }
    }
    
    // Sizes
    .button-sm {
      height: 2rem;
      padding: 0 0.75rem;
      font-size: 0.875rem;
    }
    
    .button-md {
      height: 2.5rem;
      padding: 0 1rem;
      font-size: 1rem;
    }
    
    .button-lg {
      height: 3rem;
      padding: 0 1.25rem;
      font-size: 1.125rem;
    }
  `]
})
export class ButtonComponent {
  @Input() variant: ButtonVariant = 'primary';
  @Input() size: ButtonSize = 'md';
  @Input() disabled = false;
  @Input() loading = false;
  @Input() type: 'button' | 'submit' | 'reset' = 'button';
  @Output() clicked = new EventEmitter<MouseEvent>();
  
  get buttonClasses(): string {
    return [
      'button',
      `button-${this.variant}`,
      `button-${this.size}`
    ].join(' ');
  }
  
  handleClick(event: MouseEvent): void {
    if (!this.disabled && !this.loading) {
      this.clicked.emit(event);
    }
  }
}
```

### Input Component
```typescript
// input.component.ts
@Component({
  selector: 'app-input',
  template: `
    <div class="input-wrapper">
      <label *ngIf="label" [for]="id" class="input-label">
        {{ label }}
        <span *ngIf="required" class="required">*</span>
      </label>
      
      <div class="input-container">
        <input
          [id]="id"
          [type]="type"
          [placeholder]="placeholder"
          [disabled]="disabled"
          [value]="value"
          [attr.aria-invalid]="error ? 'true' : null"
          [attr.aria-describedby]="error ? errorId : helperId"
          class="input"
          [class.input-error]="error"
          (input)="onInput($event)"
          (blur)="onBlur()"
          (focus)="onFocus()"
        />
      </div>
      
      <p *ngIf="helper && !error" [id]="helperId" class="input-helper">
        {{ helper }}
      </p>
      
      <p *ngIf="error" [id]="errorId" class="input-error-message">
        {{ error }}
      </p>
    </div>
  `,
  styles: [`
    .input-wrapper {
      display: flex;
      flex-direction: column;
      gap: 0.5rem;
    }
    
    .input-label {
      font-size: 0.875rem;
      font-weight: 500;
      color: var(--text-primary);
    }
    
    .required {
      color: var(--color-error);
    }
    
    .input {
      width: 100%;
      height: 2.5rem;
      padding: 0 0.75rem;
      border: 1px solid var(--border-default);
      border-radius: 0.375rem;
      font-size: 1rem;
      transition: all 150ms ease;
      
      &:hover:not(:disabled) {
        border-color: var(--border-focus);
      }
      
      &:focus {
        outline: none;
        border-color: var(--border-focus);
        box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
      }
      
      &:disabled {
        background: var(--bg-secondary);
        cursor: not-allowed;
      }
      
      &.input-error {
        border-color: var(--border-error);
        
        &:focus {
          box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.1);
        }
      }
    }
    
    .input-helper {
      font-size: 0.875rem;
      color: var(--text-secondary);
    }
    
    .input-error-message {
      font-size: 0.875rem;
      color: var(--color-error);
    }
  `]
})
export class InputComponent {
  @Input() id = `input-${Math.random()}`;
  @Input() label = '';
  @Input() type = 'text';
  @Input() placeholder = '';
  @Input() value = '';
  @Input() disabled = false;
  @Input() required = false;
  @Input() helper = '';
  @Input() error = '';
  @Output() valueChange = new EventEmitter<string>();
  @Output() blurred = new EventEmitter<void>();
  @Output() focused = new EventEmitter<void>();
  
  get helperId(): string {
    return `${this.id}-helper`;
  }
  
  get errorId(): string {
    return `${this.id}-error`;
  }
  
  onInput(event: Event): void {
    const value = (event.target as HTMLInputElement).value;
    this.valueChange.emit(value);
  }
  
  onBlur(): void {
    this.blurred.emit();
  }
  
  onFocus(): void {
    this.focused.emit();
  }
}
```

---

## Design Principles

### Visual Hierarchy
```yaml
hierarchy:
  primary_actions:
    color: "Brand primary"
    size: "Large (lg)"
    weight: "Bold"
    placement: "Top-right or bottom-right"
  
  secondary_actions:
    color: "Neutral or secondary"
    size: "Medium (md)"
    weight: "Medium"
    placement: "Adjacent to primary"
  
  tertiary_actions:
    color: "Ghost or link"
    size: "Small (sm) to medium"
    weight: "Normal"
    placement: "Contextual"
```

### Spacing Guidelines
```yaml
spacing:
  component_padding:
    tight: "12px (space-3)"
    normal: "16px (space-4)"
    relaxed: "24px (space-6)"
  
  component_gaps:
    tight: "8px (space-2)"
    normal: "16px (space-4)"
    relaxed: "24px (space-6)"
  
  section_spacing:
    between_sections: "48px (space-12)"
    within_section: "24px (space-6)"
  
  page_margins:
    mobile: "16px"
    tablet: "24px"
    desktop: "32px"
```

### Responsive Breakpoints
```scss
// breakpoints.scss

$breakpoint-sm: 640px;
$breakpoint-md: 768px;
$breakpoint-lg: 1024px;
$breakpoint-xl: 1280px;
$breakpoint-2xl: 1536px;

// Mixins
@mixin respond-above($breakpoint) {
  @media (min-width: $breakpoint) {
    @content;
  }
}

@mixin respond-below($breakpoint) {
  @media (max-width: $breakpoint - 1px) {
    @content;
  }
}

// Usage
.container {
  padding: 1rem;
  
  @include respond-above($breakpoint-md) {
    padding: 2rem;
  }
  
  @include respond-above($breakpoint-lg) {
    padding: 3rem;
    max-width: 1200px;
    margin: 0 auto;
  }
}
```

---

## Animation Guidelines

### Transitions
```scss
// transitions.scss

$duration-instant: 0ms;
$duration-fast: 150ms;
$duration-base: 300ms;
$duration-slow: 500ms;
$duration-slower: 700ms;

$easing-linear: linear;
$easing-in: cubic-bezier(0.4, 0, 1, 1);
$easing-out: cubic-bezier(0, 0, 0.2, 1);
$easing-in-out: cubic-bezier(0.4, 0, 0.2, 1);

// Common transitions
.transition-all {
  transition: all $duration-base $easing-in-out;
}

.transition-colors {
  transition: background-color $duration-fast $easing-in-out,
              color $duration-fast $easing-in-out,
              border-color $duration-fast $easing-in-out;
}

.transition-transform {
  transition: transform $duration-base $easing-in-out;
}
```

### Micro-interactions
```scss
// Hover effects
.hover-lift {
  transition: transform $duration-fast $easing-out;
  
  &:hover {
    transform: translateY(-2px);
  }
}

.hover-scale {
  transition: transform $duration-fast $easing-out;
  
  &:hover {
    transform: scale(1.05);
  }
}

// Focus states
.focus-ring {
  &:focus-visible {
    outline: 2px solid var(--color-primary);
    outline-offset: 2px;
  }
}
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_FRONTEND.md, CLAUDE_ACCESSIBILITY.md

