# CLAUDE_TESTING.md - Testing & Quality Assurance Guide

## Purpose
Comprehensive guidelines for testing strategies including unit, integration, E2E, performance, security, and visual testing.

**Load with**: `CLAUDE_CORE.md` + relevant domain file (BACKEND, FRONTEND, API, etc.)

---

## Table of Contents
1. [Testing Strategy](#testing-strategy)
2. [Unit Testing](#unit-testing)
3. [Integration Testing](#integration-testing)
4. [End-to-End Testing](#end-to-end-testing)
5. [Performance Testing](#performance-testing)
6. [Security Testing](#security-testing)
7. [Visual Testing](#visual-testing)

---

## Testing Strategy

### Test Pyramid
```
          /\
         /E2E\       5-10% - User journeys, critical paths
        /____\
       /      \
      /Integration\  20-30% - API, DB, Service integration
     /____________\
    /              \
   /  Unit Tests    \ 60-70% - Business logic, utilities
  /__________________\
```

### Testing Principles
```yaml
testing_principles:
  fast: "Unit tests run in milliseconds"
  isolated: "Tests don't depend on each other"
  repeatable: "Same results every time"
  self_validating: "Clear pass/fail"
  timely: "Written alongside code"
  
  coverage_targets:
    unit: "≥85%"
    integration: "Critical paths"
    e2e: "User journeys"
  
  test_data:
    strategy: "Fixtures and factories"
    isolation: "Clean state for each test"
    realistic: "Representative of production"
```

---

## Unit Testing

### Jest/Vitest Examples
```typescript
// user.service.spec.ts
import { describe, it, expect, beforeEach, jest } from '@jest/globals';
import { UserService } from './user.service';
import { UserRepository } from './user.repository';
import { EmailService } from './email.service';

describe('UserService', () => {
  let userService: UserService;
  let mockUserRepo: jest.Mocked<UserRepository>;
  let mockEmailService: jest.Mocked<EmailService>;
  
  beforeEach(() => {
    // Create mocks
    mockUserRepo = {
      findById: jest.fn(),
      findByEmail: jest.fn(),
      create: jest.fn(),
      update: jest.fn(),
      delete: jest.fn(),
    } as any;
    
    mockEmailService = {
      sendVerificationEmail: jest.fn(),
      sendPasswordResetEmail: jest.fn(),
    } as any;
    
    // Create service with mocks
    userService = new UserService(mockUserRepo, mockEmailService);
  });
  
  describe('createUser', () => {
    it('should create a new user successfully', async () => {
      // Arrange
      const userData = {
        email: 'test@example.com',
        username: 'testuser',
        password: 'SecurePass123!'
      };
      
      const expectedUser = {
        id: '123',
        email: userData.email,
        username: userData.username,
        emailVerified: false,
        createdAt: new Date()
      };
      
      mockUserRepo.findByEmail.mockResolvedValue(null);
      mockUserRepo.create.mockResolvedValue(expectedUser);
      mockEmailService.sendVerificationEmail.mockResolvedValue(undefined);
      
      // Act
      const result = await userService.createUser(userData);
      
      // Assert
      expect(result).toEqual(expectedUser);
      expect(mockUserRepo.findByEmail).toHaveBeenCalledWith(userData.email);
      expect(mockUserRepo.create).toHaveBeenCalledWith(
        expect.objectContaining({
          email: userData.email,
          username: userData.username
        })
      );
      expect(mockEmailService.sendVerificationEmail).toHaveBeenCalledWith(expectedUser);
    });
    
    it('should throw ConflictError if email already exists', async () => {
      // Arrange
      mockUserRepo.findByEmail.mockResolvedValue({ id: '456' } as any);
      
      // Act & Assert
      await expect(userService.createUser({
        email: 'existing@example.com',
        username: 'user',
        password: 'pass'
      })).rejects.toThrow('Email already registered');
      
      expect(mockUserRepo.create).not.toHaveBeenCalled();
    });
    
    it('should throw ValidationError for invalid email', async () => {
      // Act & Assert
      await expect(userService.createUser({
        email: 'invalid-email',
        username: 'user',
        password: 'pass'
      })).rejects.toThrow('Invalid email format');
    });
    
    it('should throw ValidationError for weak password', async () => {
      // Act & Assert
      await expect(userService.createUser({
        email: 'test@example.com',
        username: 'user',
        password: '123'
      })).rejects.toThrow('Password must be at least 8 characters');
    });
  });
  
  describe('updateUser', () => {
    it('should update user fields', async () => {
      const userId = '123';
      const updates = { username: 'newusername' };
      const updatedUser = { id: userId, username: 'newusername' };
      
      mockUserRepo.findById.mockResolvedValue({ id: userId } as any);
      mockUserRepo.update.mockResolvedValue(updatedUser as any);
      
      const result = await userService.updateUser(userId, updates);
      
      expect(result).toEqual(updatedUser);
      expect(mockUserRepo.update).toHaveBeenCalledWith(userId, updates);
    });
    
    it('should throw NotFoundError if user does not exist', async () => {
      mockUserRepo.findById.mockResolvedValue(null);
      
      await expect(userService.updateUser('999', {}))
        .rejects.toThrow('User not found');
    });
  });
});
```

### Test Utilities
```typescript
// test-utils.ts

// Factory pattern for test data
export class UserFactory {
  static create(overrides: Partial<User> = {}): User {
    return {
      id: faker.string.uuid(),
      email: faker.internet.email(),
      username: faker.internet.userName(),
      passwordHash: 'hashed_password',
      emailVerified: false,
      createdAt: new Date(),
      updatedAt: new Date(),
      ...overrides
    };
  }
  
  static createMany(count: number, overrides: Partial<User> = {}): User[] {
    return Array.from({ length: count }, () => this.create(overrides));
  }
}

// Test database helper
export class TestDatabase {
  private connection: Database;
  
  async setup() {
    this.connection = await createTestDatabase();
    await this.connection.migrate();
  }
  
  async teardown() {
    await this.connection.close();
  }
  
  async clear() {
    const tables = ['users', 'orders', 'products'];
    for (const table of tables) {
      await this.connection.query(`TRUNCATE ${table} CASCADE`);
    }
  }
  
  async seed(data: any) {
    // Insert test data
  }
}

// Mock API responses
export class MockAPI {
  static createServer() {
    const server = setupServer();
    
    server.use(
      rest.get('/api/users/:id', (req, res, ctx) => {
        return res(ctx.json(UserFactory.create({ id: req.params.id })));
      }),
      
      rest.post('/api/users', async (req, res, ctx) => {
        const body = await req.json();
        return res(ctx.status(201), ctx.json(UserFactory.create(body)));
      })
    );
    
    return server;
  }
}
```

---

## Integration Testing

### API Integration Tests
```typescript
// api.integration.spec.ts
import { describe, it, expect, beforeAll, afterAll, beforeEach } from '@jest/globals';
import request from 'supertest';
import { createApp } from '../app';
import { TestDatabase } from './test-utils';

describe('User API Integration Tests', () => {
  let app: Express;
  let db: TestDatabase;
  let authToken: string;
  
  beforeAll(async () => {
    db = new TestDatabase();
    await db.setup();
    app = createApp(db.connection);
  });
  
  afterAll(async () => {
    await db.teardown();
  });
  
  beforeEach(async () => {
    await db.clear();
    
    // Create test user and get auth token
    const response = await request(app)
      .post('/api/auth/login')
      .send({
        email: 'test@example.com',
        password: 'password123'
      });
    
    authToken = response.body.token;
  });
  
  describe('POST /api/users', () => {
    it('should create a new user', async () => {
      const userData = {
        email: 'newuser@example.com',
        username: 'newuser',
        password: 'SecurePass123!'
      };
      
      const response = await request(app)
        .post('/api/users')
        .send(userData)
        .expect(201);
      
      expect(response.body).toMatchObject({
        email: userData.email,
        username: userData.username
      });
      expect(response.body.password).toBeUndefined();
      expect(response.body.id).toBeDefined();
      
      // Verify in database
      const user = await db.connection.query(
        'SELECT * FROM users WHERE email = $1',
        [userData.email]
      );
      expect(user.rows).toHaveLength(1);
    });
    
    it('should return 400 for invalid data', async () => {
      const response = await request(app)
        .post('/api/users')
        .send({
          email: 'invalid-email',
          username: 'u'
        })
        .expect(400);
      
      expect(response.body.error).toMatchObject({
        code: 'VALIDATION_ERROR',
        details: expect.any(Array)
      });
    });
    
    it('should return 409 if email already exists', async () => {
      const userData = {
        email: 'existing@example.com',
        username: 'user1',
        password: 'pass123'
      };
      
      // Create first user
      await request(app).post('/api/users').send(userData);
      
      // Try to create duplicate
      const response = await request(app)
        .post('/api/users')
        .send({ ...userData, username: 'user2' })
        .expect(409);
      
      expect(response.body.error.code).toBe('CONFLICT');
    });
  });
  
  describe('GET /api/users/:id', () => {
    it('should return user by id', async () => {
      const user = await db.seed({
        users: [{ email: 'test@example.com', username: 'testuser' }]
      });
      
      const response = await request(app)
        .get(`/api/users/${user.id}`)
        .set('Authorization', `Bearer ${authToken}`)
        .expect(200);
      
      expect(response.body).toMatchObject({
        id: user.id,
        email: user.email,
        username: user.username
      });
    });
    
    it('should return 401 without auth token', async () => {
      await request(app)
        .get('/api/users/123')
        .expect(401);
    });
    
    it('should return 404 for non-existent user', async () => {
      await request(app)
        .get('/api/users/999')
        .set('Authorization', `Bearer ${authToken}`)
        .expect(404);
    });
  });
});
```

### Database Integration Tests
```typescript
// repository.integration.spec.ts
describe('UserRepository Integration Tests', () => {
  let repository: UserRepository;
  let db: TestDatabase;
  
  beforeAll(async () => {
    db = new TestDatabase();
    await db.setup();
    repository = new UserRepository(db.connection);
  });
  
  beforeEach(async () => {
    await db.clear();
  });
  
  it('should create and retrieve user', async () => {
    const user = await repository.create({
      email: 'test@example.com',
      username: 'testuser',
      passwordHash: 'hashed'
    });
    
    expect(user.id).toBeDefined();
    
    const retrieved = await repository.findById(user.id);
    expect(retrieved).toMatchObject({
      email: user.email,
      username: user.username
    });
  });
  
  it('should handle transactions', async () => {
    await db.connection.transaction(async (trx) => {
      const user = await repository.create({
        email: 'test@example.com',
        username: 'testuser'
      }, trx);
      
      // Simulate error
      throw new Error('Rollback');
    }).catch(() => {});
    
    // User should not exist due to rollback
    const users = await repository.findAll();
    expect(users).toHaveLength(0);
  });
});
```

---

## End-to-End Testing

### Playwright E2E Tests
```typescript
// e2e/user-flow.spec.ts
import { test, expect } from '@playwright/test';

test.describe('User Registration Flow', () => {
  test('should complete user registration', async ({ page }) => {
    // Navigate to signup page
    await page.goto('/signup');
    
    // Fill form
    await page.fill('input[name="email"]', 'newuser@example.com');
    await page.fill('input[name="username"]', 'newuser');
    await page.fill('input[name="password"]', 'SecurePass123!');
    await page.fill('input[name="confirmPassword"]', 'SecurePass123!');
    
    // Submit form
    await page.click('button[type="submit"]');
    
    // Wait for redirect to dashboard
    await expect(page).toHaveURL('/dashboard');
    
    // Verify welcome message
    await expect(page.locator('h1')).toContainText('Welcome, newuser!');
  });
  
  test('should show validation errors', async ({ page }) => {
    await page.goto('/signup');
    
    // Submit empty form
    await page.click('button[type="submit"]');
    
    // Check error messages
    await expect(page.locator('text=Email is required')).toBeVisible();
    await expect(page.locator('text=Password is required')).toBeVisible();
  });
  
  test('should handle server errors gracefully', async ({ page }) => {
    // Mock API to return error
    await page.route('/api/users', (route) => {
      route.fulfill({
        status: 500,
        body: JSON.stringify({ error: 'Internal server error' })
      });
    });
    
    await page.goto('/signup');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'pass123');
    await page.click('button[type="submit"]');
    
    // Check error toast
    await expect(page.locator('.toast-error')).toContainText('Something went wrong');
  });
});

test.describe('User Login Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Create test user
    await page.request.post('/api/users', {
      data: {
        email: 'test@example.com',
        username: 'testuser',
        password: 'password123'
      }
    });
  });
  
  test('should login successfully', async ({ page }) => {
    await page.goto('/login');
    
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'password123');
    await page.click('button[type="submit"]');
    
    await expect(page).toHaveURL('/dashboard');
  });
  
  test('should remember user session', async ({ page, context }) => {
    // Login
    await page.goto('/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'password123');
    await page.check('input[name="rememberMe"]');
    await page.click('button[type="submit"]');
    
    // Close and reopen browser
    await page.close();
    const newPage = await context.newPage();
    await newPage.goto('/dashboard');
    
    // Should still be logged in
    await expect(newPage).toHaveURL('/dashboard');
  });
});
```

---

## Performance Testing

### Load Testing with k6
```javascript
// load-test.js
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const responseTime = new Trend('response_time');

// Test configuration
export const options = {
  stages: [
    { duration: '2m', target: 100 },  // Ramp up to 100 users
    { duration: '5m', target: 100 },  // Stay at 100 users
    { duration: '2m', target: 200 },  // Ramp up to 200 users
    { duration: '5m', target: 200 },  // Stay at 200 users
    { duration: '2m', target: 0 },    // Ramp down
  ],
  thresholds: {
    'http_req_duration': ['p(95)<500', 'p(99)<1000'],
    'http_req_failed': ['rate<0.01'],
    'errors': ['rate<0.05'],
  },
};

export default function() {
  // Test user registration
  const payload = JSON.stringify({
    email: `user-${__VU}-${__ITER}@example.com`,
    username: `user${__VU}${__ITER}`,
    password: 'TestPass123!'
  });
  
  const params = {
    headers: { 'Content-Type': 'application/json' },
  };
  
  const startTime = Date.now();
  const response = http.post(
    'https://api.example.com/users',
    payload,
    params
  );
  const duration = Date.now() - startTime;
  
  // Record metrics
  responseTime.add(duration);
  errorRate.add(response.status !== 201);
  
  // Assertions
  check(response, {
    'status is 201': (r) => r.status === 201,
    'response time < 500ms': () => duration < 500,
    'has user id': (r) => JSON.parse(r.body).id !== undefined,
  });
  
  sleep(1);
}
```

---

## Security Testing

### OWASP ZAP Automation
```yaml
# zap-scan.yaml
env:
  contexts:
    - name: "app-context"
      urls:
        - "https://staging.example.com"
      includePaths:
        - "https://staging.example.com/.*"
      excludePaths:
        - "https://staging.example.com/logout"
      authentication:
        method: "form"
        parameters:
          loginUrl: "https://staging.example.com/login"
          loginRequestData: "email=test@example.com&password=testpass"
        verification:
          method: "response"
          loggedInRegex: "\\Qlogout\\E"
          loggedOutRegex: "\\Qlogin\\E"
      users:
        - name: "test-user"
          credentials:
            email: "test@example.com"
            password: "testpass"

jobs:
  - type: "passiveScan-config"
    parameters:
      maxAlertsPerRule: 10
  
  - type: "spider"
    parameters:
      context: "app-context"
      user: "test-user"
      maxDuration: 10
  
  - type: "activeScan"
    parameters:
      context: "app-context"
      user: "test-user"
      policy: "API-scan-minimal"
  
  - type: "report"
    parameters:
      template: "modern"
      reportDir: "reports"
      reportFile: "zap-report"
      reportTitle: "Security Scan Report"
```

---

## Visual Testing

### Visual Regression with Playwright
```typescript
// visual.spec.ts
import { test, expect } from '@playwright/test';

test.describe('Visual Regression Tests', () => {
  test('homepage should match snapshot', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveScreenshot('homepage.png');
  });
  
  test('user dashboard should match snapshot', async ({ page }) => {
    // Login
    await page.goto('/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'password');
    await page.click('button[type="submit"]');
    
    // Take screenshot
    await expect(page).toHaveScreenshot('dashboard.png');
  });
  
  test('responsive layout on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('/');
    await expect(page).toHaveScreenshot('homepage-mobile.png');
  });
});
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_BACKEND.md, CLAUDE_FRONTEND.md, CLAUDE_SECURITY.md

