# CLAUDE_STANDARDS.md - Coding Standards & Conventions

## Purpose
Universal coding standards, naming conventions, and style guidelines for consistent code across all projects.

**Load with**: `CLAUDE_CORE.md`

---

## Universal Naming Conventions

### File Naming
```yaml
files:
  components: "kebab-case"               # user-profile.component.ts
  services: "kebab-case.service"         # auth.service.ts
  controllers: "kebab-case.controller"   # users.controller.ts
  interfaces: "PascalCase + I prefix"    # IUserProfile.ts
  types: "PascalCase + Type suffix"      # UserType.ts
  enums: "PascalCase singular"           # UserRole.ts
  constants: "SCREAMING_SNAKE_CASE"      # MAX_RETRIES.ts
  utils: "kebab-case.util"               # string.util.ts
  tests: "kebab-case.test/spec"          # user-service.test.ts
  config: "kebab-case.config"            # database.config.ts
```

### Code Naming
```typescript
// Classes: PascalCase
class UserService {}
class PaymentProcessor {}

// Interfaces: PascalCase with I prefix
interface IUserRepository {}
interface IEmailService {}

// Types: PascalCase
type UserId = string;
type UserRole = 'admin' | 'user' | 'moderator';

// Functions/Methods: camelCase
function calculateTotal() {}
function getUserById(id: string) {}

// Variables: camelCase
const userName = 'John';
let isActive = true;

// Constants: SCREAMING_SNAKE_CASE
const MAX_RETRIES = 3;
const API_BASE_URL = 'https://api.example.com';
const DEFAULT_TIMEOUT = 5000;

// Private members: prefix with underscore
class User {
  private _id: string;
  private _email: string;
  
  get id() { return this._id; }
}

// Boolean variables: is/has/can prefix
const isValid = true;
const hasPermission = false;
const canEdit = true;

// Arrays: plural nouns
const users = [];
const orders = [];
const productIds = [];

// Functions returning boolean: is/has/can prefix
function isValidEmail(email: string): boolean {}
function hasAccess(user: User): boolean {}
function canDelete(resource: Resource): boolean {}
```

### Database Naming
```sql
-- Tables: snake_case plural
CREATE TABLE user_accounts ();
CREATE TABLE order_items ();
CREATE TABLE product_categories ();

-- Columns: snake_case
CREATE TABLE users (
    user_id UUID PRIMARY KEY,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email_address VARCHAR(255),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    is_active BOOLEAN
);

-- Indexes: idx_table_columns
CREATE INDEX idx_users_email ON users(email_address);
CREATE INDEX idx_orders_user_created ON orders(user_id, created_at);

-- Constraints
-- Primary key: pk_tablename
ALTER TABLE users ADD CONSTRAINT pk_users PRIMARY KEY (user_id);

-- Foreign key: fk_source_target
ALTER TABLE orders ADD CONSTRAINT fk_orders_users 
    FOREIGN KEY (user_id) REFERENCES users(user_id);

-- Unique: uq_table_columns
ALTER TABLE users ADD CONSTRAINT uq_users_email 
    UNIQUE (email_address);

-- Check: chk_table_description
ALTER TABLE products ADD CONSTRAINT chk_products_price 
    CHECK (price > 0);

-- Stored Procedures: sp_action_entity
CREATE PROCEDURE sp_get_user_orders() ...
CREATE PROCEDURE sp_calculate_order_total() ...

-- Functions: fn_action_entity
CREATE FUNCTION fn_calculate_discount() ...
CREATE FUNCTION fn_validate_email() ...
```

---

## Code Style Guide

### TypeScript/JavaScript
```typescript
// Use explicit types
function calculateTotal(items: OrderItem[]): number {
  return items.reduce((sum, item) => sum + item.price, 0);
}

// Avoid 'any' type
// ❌ BAD
function process(data: any) {}

// ✅ GOOD
function process(data: ProcessData | unknown) {}

// Use const for immutable values
const MAX_ITEMS = 100;
const config = { timeout: 5000 };

// Use let for mutable values, avoid var
let counter = 0;

// Use arrow functions for callbacks
items.map(item => item.id);
users.filter(user => user.isActive);

// Use async/await over promises
// ❌ BAD
function getUser(id: string) {
  return fetch(`/api/users/${id}`)
    .then(response => response.json())
    .then(data => data)
    .catch(error => console.error(error));
}

// ✅ GOOD
async function getUser(id: string): Promise<User> {
  try {
    const response = await fetch(`/api/users/${id}`);
    return await response.json();
  } catch (error) {
    console.error('Failed to fetch user:', error);
    throw error;
  }
}

// Use destructuring
// ❌ BAD
const name = user.name;
const email = user.email;
const age = user.age;

// ✅ GOOD
const { name, email, age } = user;

// Use template literals
// ❌ BAD
const message = 'Hello, ' + user.name + '!';

// ✅ GOOD
const message = `Hello, ${user.name}!`;

// Use optional chaining
const city = user?.address?.city;

// Use nullish coalescing
const name = user.name ?? 'Anonymous';
```

### Python
```python
# Follow PEP 8
# Functions: snake_case
def calculate_total(items):
    return sum(item.price for item in items)

# Classes: PascalCase
class UserService:
    def __init__(self, repository):
        self.repository = repository
    
    def get_user(self, user_id: str) -> User:
        return self.repository.find_by_id(user_id)

# Constants: SCREAMING_SNAKE_CASE
MAX_RETRIES = 3
DEFAULT_TIMEOUT = 5.0

# Private methods: prefix with underscore
class EmailService:
    def send_email(self, to: str, subject: str):
        self._validate_email(to)
        self._send(to, subject)
    
    def _validate_email(self, email: str):
        # Private helper method
        pass
    
    def _send(self, to: str, subject: str):
        # Private implementation
        pass

# Type hints
def process_order(order_id: str, items: List[OrderItem]) -> Order:
    pass

# Docstrings
def calculate_discount(total: float, discount_rate: float) -> float:
    """
    Calculate discount amount.
    
    Args:
        total: The total amount before discount
        discount_rate: Discount rate as decimal (e.g., 0.1 for 10%)
    
    Returns:
        The discount amount
    
    Raises:
        ValueError: If discount_rate is negative or > 1
    """
    if discount_rate < 0 or discount_rate > 1:
        raise ValueError("Discount rate must be between 0 and 1")
    
    return total * discount_rate
```

---

## Documentation Standards

### Code Comments
```typescript
// Single-line comments for brief explanations
// Calculate total price including tax

/*
 * Multi-line comments for detailed explanations
 * 
 * This function processes user data by:
 * 1. Validating the input
 * 2. Transforming the data
 * 3. Saving to database
 */

/**
 * JSDoc/TSDoc for functions and classes
 * 
 * Calculates the total price including tax and discounts
 * 
 * @param items - Array of items in the order
 * @param taxRate - Tax rate as decimal (e.g., 0.08 for 8%)
 * @param discountCode - Optional discount code
 * @returns Total price with tax and discounts applied
 * @throws {ValidationError} If items array is empty
 * @example
 * ```typescript
 * const total = calculateTotal(
 *   [{ price: 10, quantity: 2 }],
 *   0.08,
 *   'SAVE10'
 * );
 * // Returns: 19.44
 * ```
 */
function calculateTotal(
  items: OrderItem[],
  taxRate: number,
  discountCode?: string
): number {
  // Implementation
}
```

### README Structure
```markdown
# Project Name

Brief description of what the project does.

## Features

- Feature 1
- Feature 2
- Feature 3

## Prerequisites

- Node.js 18+
- PostgreSQL 14+
- Redis 7+

## Installation

```bash
npm install
cp .env.example .env
npm run db:migrate
```

## Usage

```bash
npm run dev
```

## Configuration

Environment variables:
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `JWT_SECRET` - Secret for JWT tokens

## Testing

```bash
npm run test          # Run all tests
npm run test:unit     # Unit tests only
npm run test:e2e      # E2E tests only
```

## Deployment

[Deployment instructions]

## Contributing

[Contributing guidelines]

## License

[License information]
```

---

## Git Commit Standards

### Conventional Commits
```bash
# Format
<type>(<scope>): <subject>

<body>

<footer>

# Types
feat:     # New feature
fix:      # Bug fix
docs:     # Documentation changes
style:    # Code style changes (formatting, etc.)
refactor: # Code refactoring
test:     # Adding or updating tests
chore:    # Maintenance tasks
perf:     # Performance improvements
ci:       # CI/CD changes
build:    # Build system changes

# Examples
feat(auth): add OAuth2 login support

fix(api): resolve null pointer in user service

docs(readme): update installation instructions

refactor(database): extract query builder to separate class

test(users): add integration tests for user service

# Breaking changes
feat(api)!: change user endpoint response structure

BREAKING CHANGE: User API now returns nested profile object
instead of flat structure
```

### Branch Naming
```bash
# Format: type/description

# Feature branches
feature/user-authentication
feature/payment-integration

# Bug fixes
bugfix/login-error
bugfix/memory-leak

# Hot fixes
hotfix/critical-security-patch
hotfix/production-crash

# Releases
release/v1.2.0
release/v2.0.0-beta

# Examples
git checkout -b feature/add-user-profile
git checkout -b bugfix/fix-null-pointer
git checkout -b hotfix/security-vulnerability
```

---

## Error Handling Standards

### Error Messages
```typescript
// ❌ BAD - Vague error messages
throw new Error('Error');
throw new Error('Something went wrong');
throw new Error('Invalid');

// ✅ GOOD - Descriptive error messages
throw new Error('Email address is required');
throw new Error('Password must be at least 8 characters');
throw new Error('User with email "user@example.com" already exists');

// ✅ GOOD - Error codes with details
throw new ApplicationError(
  'VALIDATION_ERROR',
  'Invalid email format',
  { field: 'email', value: invalidEmail }
);
```

### Error Logging
```typescript
// Include context in error logs
logger.error('Failed to process order', {
  error: error.message,
  stack: error.stack,
  orderId: order.id,
  userId: user.id,
  timestamp: new Date().toISOString()
});

// Never log sensitive data
// ❌ BAD
logger.error('Login failed', { password: user.password });

// ✅ GOOD
logger.error('Login failed', { userId: user.id, ipAddress: req.ip });
```

---

## Code Review Standards

### Checklist
```yaml
functionality:
  - Code works as intended
  - Edge cases handled
  - Error handling present
  - No obvious bugs

quality:
  - Follows naming conventions
  - Properly structured
  - No code duplication
  - Adheres to SOLID principles

testing:
  - Unit tests present
  - Tests pass
  - Coverage adequate (≥85%)
  - Edge cases tested

security:
  - No security vulnerabilities
  - Input validation present
  - No hardcoded secrets
  - Proper authentication/authorization

documentation:
  - Code self-documenting
  - Complex logic commented
  - README updated if needed
  - API docs updated

performance:
  - No obvious bottlenecks
  - Database queries optimized
  - Caching implemented where appropriate
  - Resource usage reasonable
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_PATTERNS.md, CLAUDE_CORE.md

