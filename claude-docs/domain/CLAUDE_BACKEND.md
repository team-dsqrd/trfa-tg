# CLAUDE_BACKEND.md - Backend Development Guide

## Purpose
Comprehensive guidelines for backend development including API design, database architecture, business logic implementation, and server-side best practices.

**Load with**: `CLAUDE_CORE.md` + `domain/CLAUDE_API.md` (for API-specific guidance)

---

## Table of Contents
1. [Architecture Patterns](#architecture-patterns)
2. [Database Design](#database-design)
3. [Business Logic](#business-logic)
4. [Authentication & Authorization](#authentication--authorization)
5. [Error Handling](#error-handling)
6. [Performance Optimization](#performance-optimization)
7. [Testing Strategy](#testing-strategy)

---

## Architecture Patterns

### Layered Architecture
```typescript
// Recommended structure
project/
├── controllers/      // HTTP request handling
├── services/         // Business logic
├── repositories/     // Data access layer
├── models/           // Data models/entities
├── middleware/       // Request processing
├── utils/            // Utility functions
└── config/           // Configuration
```

### Clean Architecture Principles
```typescript
interface CleanArchitecture {
  entities: {
    description: 'Business objects with enterprise logic';
    dependencies: 'None - pure business logic';
  };
  
  useCases: {
    description: 'Application-specific business rules';
    dependencies: 'Entities only';
  };
  
  interfaces: {
    description: 'Adapters for external systems';
    dependencies: 'Use cases and entities';
  };
  
  frameworks: {
    description: 'External frameworks and drivers';
    dependencies: 'Everything else';
  };
}
```

### Microservices Pattern
```yaml
microservices:
  principles:
    - Single Responsibility
    - Bounded Context (DDD)
    - Independent deployment
    - Technology heterogeneity
    - Fault isolation
  
  communication:
    synchronous:
      - REST APIs (HTTP/HTTPS)
      - gRPC (high performance)
      - GraphQL (flexible queries)
    
    asynchronous:
      - Message queues (RabbitMQ, Kafka)
      - Event streams (EventBridge, Pub/Sub)
      - WebHooks
  
  patterns:
    api_gateway: "Single entry point"
    service_mesh: "Service-to-service communication"
    saga: "Distributed transactions"
    cqrs: "Command Query Responsibility Segregation"
```

---

## Database Design

### Schema Design Principles
```sql
-- 1. Normalization (to 3NF)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(50) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE user_profiles (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    bio TEXT,
    avatar_url VARCHAR(500)
);

-- 2. Indexes for performance
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_created_at ON users(created_at DESC);

-- 3. Constraints for data integrity
ALTER TABLE users 
    ADD CONSTRAINT check_email_format 
    CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$');

-- 4. Audit fields
ALTER TABLE users 
    ADD COLUMN deleted_at TIMESTAMP NULL,
    ADD COLUMN deleted_by UUID REFERENCES users(id);
```

### Database Patterns

#### Repository Pattern
```typescript
interface IRepository<T> {
  findById(id: string): Promise<T | null>;
  findAll(filters?: object): Promise<T[]>;
  create(entity: T): Promise<T>;
  update(id: string, entity: Partial<T>): Promise<T>;
  delete(id: string): Promise<void>;
}

class UserRepository implements IRepository<User> {
  constructor(private db: Database) {}
  
  async findById(id: string): Promise<User | null> {
    const result = await this.db.query(
      'SELECT * FROM users WHERE id = $1 AND deleted_at IS NULL',
      [id]
    );
    return result.rows[0] || null;
  }
  
  async findAll(filters: UserFilters = {}): Promise<User[]> {
    let query = 'SELECT * FROM users WHERE deleted_at IS NULL';
    const params: any[] = [];
    
    if (filters.email) {
      params.push(filters.email);
      query += ` AND email = $${params.length}`;
    }
    
    if (filters.createdAfter) {
      params.push(filters.createdAfter);
      query += ` AND created_at > $${params.length}`;
    }
    
    query += ' ORDER BY created_at DESC';
    
    const result = await this.db.query(query, params);
    return result.rows;
  }
  
  async create(user: User): Promise<User> {
    const result = await this.db.query(
      `INSERT INTO users (email, username, password_hash)
       VALUES ($1, $2, $3)
       RETURNING *`,
      [user.email, user.username, user.passwordHash]
    );
    return result.rows[0];
  }
}
```

#### Unit of Work Pattern
```typescript
class UnitOfWork {
  private transactions: Map<string, Transaction> = new Map();
  
  async execute<T>(work: (uow: UnitOfWork) => Promise<T>): Promise<T> {
    const client = await this.db.connect();
    
    try {
      await client.query('BEGIN');
      const result = await work(this);
      await client.query('COMMIT');
      return result;
    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }
  }
  
  getRepository<T>(type: new () => T): IRepository<T> {
    // Return repository bound to current transaction
  }
}

// Usage
await unitOfWork.execute(async (uow) => {
  const userRepo = uow.getRepository(User);
  const orderRepo = uow.getRepository(Order);
  
  const user = await userRepo.create(newUser);
  const order = await orderRepo.create({ userId: user.id });
  
  // Both operations committed or rolled back together
});
```

### Query Optimization
```sql
-- 1. Use EXPLAIN ANALYZE to identify slow queries
EXPLAIN ANALYZE
SELECT u.*, p.* 
FROM users u
LEFT JOIN user_profiles p ON u.id = p.user_id
WHERE u.created_at > '2025-01-01'
ORDER BY u.created_at DESC
LIMIT 20;

-- 2. Avoid N+1 queries - use joins or batch loading
-- BAD: N+1 query
SELECT * FROM orders WHERE user_id = $1;  -- Called N times

-- GOOD: Single query with join
SELECT o.*, u.username, u.email
FROM orders o
JOIN users u ON o.user_id = u.id
WHERE o.status = 'pending';

-- 3. Use pagination for large datasets
SELECT * FROM users
ORDER BY created_at DESC
LIMIT 20 OFFSET 40;  -- Page 3

-- Better: Cursor-based pagination
SELECT * FROM users
WHERE created_at < $1  -- Last timestamp from previous page
ORDER BY created_at DESC
LIMIT 20;

-- 4. Use partial indexes for filtered queries
CREATE INDEX idx_active_users 
ON users(created_at) 
WHERE deleted_at IS NULL;
```

### Database Migrations
```typescript
// Migration file: 001_create_users_table.ts
export async function up(db: Database): Promise<void> {
  await db.query(`
    CREATE TABLE users (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      email VARCHAR(255) UNIQUE NOT NULL,
      username VARCHAR(50) UNIQUE NOT NULL,
      password_hash VARCHAR(255) NOT NULL,
      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
      deleted_at TIMESTAMP NULL
    );
    
    CREATE INDEX idx_users_email ON users(email);
    CREATE INDEX idx_users_username ON users(username);
  `);
}

export async function down(db: Database): Promise<void> {
  await db.query('DROP TABLE IF EXISTS users CASCADE;');
}
```

---

## Business Logic

### Service Layer Pattern
```typescript
class UserService {
  constructor(
    private userRepo: IRepository<User>,
    private emailService: EmailService,
    private logger: Logger
  ) {}
  
  async createUser(dto: CreateUserDto): Promise<User> {
    // 1. Validation
    this.validateUserData(dto);
    
    // 2. Check business rules
    const existingUser = await this.userRepo.findByEmail(dto.email);
    if (existingUser) {
      throw new ConflictError('Email already registered');
    }
    
    // 3. Execute business logic
    const passwordHash = await bcrypt.hash(dto.password, 10);
    const user = await this.userRepo.create({
      ...dto,
      passwordHash,
      emailVerified: false
    });
    
    // 4. Side effects
    await this.emailService.sendVerificationEmail(user);
    
    // 5. Logging
    this.logger.info('User created', { userId: user.id });
    
    return user;
  }
  
  private validateUserData(dto: CreateUserDto): void {
    if (!dto.email || !this.isValidEmail(dto.email)) {
      throw new ValidationError('Invalid email format');
    }
    
    if (!dto.password || dto.password.length < 8) {
      throw new ValidationError('Password must be at least 8 characters');
    }
  }
}
```

### Domain-Driven Design (DDD)
```typescript
// Value Object
class Email {
  private readonly value: string;
  
  constructor(email: string) {
    if (!this.isValid(email)) {
      throw new Error('Invalid email format');
    }
    this.value = email.toLowerCase();
  }
  
  private isValid(email: string): boolean {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
  }
  
  toString(): string {
    return this.value;
  }
}

// Entity
class User {
  constructor(
    private readonly id: string,
    private email: Email,
    private username: string,
    private passwordHash: string
  ) {}
  
  // Business methods
  changeEmail(newEmail: Email): void {
    if (this.email.toString() === newEmail.toString()) {
      throw new Error('New email must be different');
    }
    this.email = newEmail;
  }
  
  verifyPassword(plainPassword: string): boolean {
    return bcrypt.compareSync(plainPassword, this.passwordHash);
  }
}

// Aggregate Root
class Order {
  private items: OrderItem[] = [];
  private status: OrderStatus = OrderStatus.DRAFT;
  
  addItem(product: Product, quantity: number): void {
    // Business rule: Cannot modify completed orders
    if (this.status !== OrderStatus.DRAFT) {
      throw new Error('Cannot modify completed order');
    }
    
    // Business rule: Check inventory
    if (product.stock < quantity) {
      throw new Error('Insufficient stock');
    }
    
    this.items.push(new OrderItem(product, quantity));
  }
  
  submit(): void {
    // Business rule: Order must have items
    if (this.items.length === 0) {
      throw new Error('Order must contain at least one item');
    }
    
    this.status = OrderStatus.PENDING;
  }
}
```

---

## Authentication & Authorization

### JWT-Based Authentication
```typescript
interface JWTPayload {
  userId: string;
  email: string;
  roles: string[];
  iat: number;
  exp: number;
}

class AuthService {
  constructor(
    private jwtSecret: string,
    private userRepo: IRepository<User>
  ) {}
  
  async login(email: string, password: string): Promise<TokenPair> {
    // 1. Find user
    const user = await this.userRepo.findByEmail(email);
    if (!user) {
      throw new UnauthorizedError('Invalid credentials');
    }
    
    // 2. Verify password
    const isValid = await bcrypt.compare(password, user.passwordHash);
    if (!isValid) {
      throw new UnauthorizedError('Invalid credentials');
    }
    
    // 3. Generate tokens
    const accessToken = this.generateAccessToken(user);
    const refreshToken = this.generateRefreshToken(user);
    
    // 4. Store refresh token
    await this.storeRefreshToken(user.id, refreshToken);
    
    return { accessToken, refreshToken };
  }
  
  private generateAccessToken(user: User): string {
    const payload: JWTPayload = {
      userId: user.id,
      email: user.email,
      roles: user.roles,
      iat: Date.now(),
      exp: Date.now() + 15 * 60 * 1000 // 15 minutes
    };
    
    return jwt.sign(payload, this.jwtSecret);
  }
  
  async verifyToken(token: string): Promise<JWTPayload> {
    try {
      return jwt.verify(token, this.jwtSecret) as JWTPayload;
    } catch (error) {
      throw new UnauthorizedError('Invalid or expired token');
    }
  }
}
```

### Role-Based Access Control (RBAC)
```typescript
enum Permission {
  USER_READ = 'user:read',
  USER_WRITE = 'user:write',
  USER_DELETE = 'user:delete',
  ORDER_READ = 'order:read',
  ORDER_WRITE = 'order:write',
  ADMIN_ACCESS = 'admin:access'
}

enum Role {
  USER = 'user',
  MODERATOR = 'moderator',
  ADMIN = 'admin'
}

const rolePermissions: Record<Role, Permission[]> = {
  [Role.USER]: [
    Permission.USER_READ,
    Permission.ORDER_READ
  ],
  [Role.MODERATOR]: [
    Permission.USER_READ,
    Permission.USER_WRITE,
    Permission.ORDER_READ,
    Permission.ORDER_WRITE
  ],
  [Role.ADMIN]: Object.values(Permission)
};

// Middleware
function requirePermission(permission: Permission) {
  return async (req: Request, res: Response, next: NextFunction) => {
    const user = req.user;
    
    if (!user) {
      return res.status(401).json({ error: 'Unauthorized' });
    }
    
    const hasPermission = user.roles.some(role => 
      rolePermissions[role]?.includes(permission)
    );
    
    if (!hasPermission) {
      return res.status(403).json({ error: 'Forbidden' });
    }
    
    next();
  };
}

// Usage
app.delete('/api/users/:id', 
  requirePermission(Permission.USER_DELETE),
  userController.deleteUser
);
```

---

## Error Handling

### Custom Error Classes
```typescript
class ApplicationError extends Error {
  constructor(
    message: string,
    public statusCode: number,
    public code: string,
    public details?: any
  ) {
    super(message);
    this.name = this.constructor.name;
    Error.captureStackTrace(this, this.constructor);
  }
}

class ValidationError extends ApplicationError {
  constructor(message: string, details?: any) {
    super(message, 400, 'VALIDATION_ERROR', details);
  }
}

class NotFoundError extends ApplicationError {
  constructor(resource: string, id: string) {
    super(
      `${resource} with id ${id} not found`,
      404,
      'NOT_FOUND'
    );
  }
}

class UnauthorizedError extends ApplicationError {
  constructor(message: string = 'Unauthorized') {
    super(message, 401, 'UNAUTHORIZED');
  }
}

class ConflictError extends ApplicationError {
  constructor(message: string) {
    super(message, 409, 'CONFLICT');
  }
}
```

### Global Error Handler
```typescript
function errorHandler(
  error: Error,
  req: Request,
  res: Response,
  next: NextFunction
) {
  // Log error
  logger.error('Request error', {
    error: error.message,
    stack: error.stack,
    path: req.path,
    method: req.method,
    userId: req.user?.id
  });
  
  // Handle known errors
  if (error instanceof ApplicationError) {
    return res.status(error.statusCode).json({
      error: {
        code: error.code,
        message: error.message,
        details: error.details
      }
    });
  }
  
  // Handle validation errors (from libraries)
  if (error.name === 'ValidationError') {
    return res.status(400).json({
      error: {
        code: 'VALIDATION_ERROR',
        message: error.message
      }
    });
  }
  
  // Handle unexpected errors
  return res.status(500).json({
    error: {
      code: 'INTERNAL_ERROR',
      message: 'An unexpected error occurred'
    }
  });
}

app.use(errorHandler);
```

---

## Performance Optimization

### Caching Strategies
```typescript
class CacheService {
  constructor(private redis: Redis) {}
  
  // Cache-Aside (Lazy Loading)
  async get<T>(key: string, fetcher: () => Promise<T>): Promise<T> {
    const cached = await this.redis.get(key);
    
    if (cached) {
      return JSON.parse(cached);
    }
    
    const data = await fetcher();
    await this.redis.setex(key, 3600, JSON.stringify(data));
    return data;
  }
  
  // Write-Through Cache
  async set<T>(key: string, value: T): Promise<void> {
    await Promise.all([
      this.redis.setex(key, 3600, JSON.stringify(value)),
      this.database.save(key, value)
    ]);
  }
  
  // Cache Invalidation
  async invalidate(pattern: string): Promise<void> {
    const keys = await this.redis.keys(pattern);
    if (keys.length > 0) {
      await this.redis.del(...keys);
    }
  }
}

// Usage
const userService = {
  async getUser(id: string): Promise<User> {
    return cache.get(`user:${id}`, async () => {
      return await userRepo.findById(id);
    });
  },
  
  async updateUser(id: string, data: Partial<User>): Promise<User> {
    const user = await userRepo.update(id, data);
    await cache.invalidate(`user:${id}*`);
    return user;
  }
};
```

### Database Connection Pooling
```typescript
const pool = new Pool({
  host: process.env.DB_HOST,
  port: parseInt(process.env.DB_PORT),
  database: process.env.DB_NAME,
  user: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  
  // Pool configuration
  min: 2,                    // Minimum connections
  max: 10,                   // Maximum connections
  idleTimeoutMillis: 30000,  // Close idle connections after 30s
  connectionTimeoutMillis: 2000, // Wait 2s for available connection
});

// Always release connections
async function queryDatabase(sql: string, params: any[]) {
  const client = await pool.connect();
  try {
    const result = await client.query(sql, params);
    return result;
  } finally {
    client.release();
  }
}
```

### Async Processing
```typescript
// Job Queue for background processing
class JobQueue {
  constructor(private queue: Queue) {}
  
  async addJob(jobName: string, data: any, options?: JobOptions) {
    await this.queue.add(jobName, data, {
      attempts: 3,
      backoff: {
        type: 'exponential',
        delay: 1000
      },
      removeOnComplete: true,
      ...options
    });
  }
}

// Worker
queue.process('send-email', async (job) => {
  const { to, subject, body } = job.data;
  await emailService.send(to, subject, body);
});

// Usage in controller
app.post('/api/users', async (req, res) => {
  const user = await userService.createUser(req.body);
  
  // Offload email sending to background
  await jobQueue.addJob('send-email', {
    to: user.email,
    subject: 'Welcome!',
    body: 'Thanks for signing up'
  });
  
  res.status(201).json(user);
});
```

---

## Testing Strategy

### Unit Testing
```typescript
describe('UserService', () => {
  let userService: UserService;
  let mockUserRepo: jest.Mocked<IRepository<User>>;
  let mockEmailService: jest.Mocked<EmailService>;
  
  beforeEach(() => {
    mockUserRepo = {
      findByEmail: jest.fn(),
      create: jest.fn(),
    } as any;
    
    mockEmailService = {
      sendVerificationEmail: jest.fn(),
    } as any;
    
    userService = new UserService(mockUserRepo, mockEmailService);
  });
  
  describe('createUser', () => {
    it('should create a new user', async () => {
      const dto = {
        email: 'test@example.com',
        username: 'testuser',
        password: 'password123'
      };
      
      mockUserRepo.findByEmail.mockResolvedValue(null);
      mockUserRepo.create.mockResolvedValue({
        id: '123',
        ...dto,
        passwordHash: 'hashed'
      });
      
      const user = await userService.createUser(dto);
      
      expect(user).toBeDefined();
      expect(user.email).toBe(dto.email);
      expect(mockEmailService.sendVerificationEmail).toHaveBeenCalledWith(user);
    });
    
    it('should throw error if email exists', async () => {
      mockUserRepo.findByEmail.mockResolvedValue({ id: '123' } as User);
      
      await expect(userService.createUser({
        email: 'existing@example.com',
        username: 'user',
        password: 'pass'
      })).rejects.toThrow(ConflictError);
    });
  });
});
```

### Integration Testing
```typescript
describe('User API', () => {
  let app: Express;
  let db: Database;
  
  beforeAll(async () => {
    db = await setupTestDatabase();
    app = createApp(db);
  });
  
  afterAll(async () => {
    await db.close();
  });
  
  beforeEach(async () => {
    await db.query('TRUNCATE users CASCADE');
  });
  
  describe('POST /api/users', () => {
    it('should create a new user', async () => {
      const response = await request(app)
        .post('/api/users')
        .send({
          email: 'test@example.com',
          username: 'testuser',
          password: 'password123'
        })
        .expect(201);
      
      expect(response.body).toMatchObject({
        email: 'test@example.com',
        username: 'testuser'
      });
      expect(response.body.password).toBeUndefined();
      
      // Verify in database
      const user = await db.query(
        'SELECT * FROM users WHERE email = $1',
        ['test@example.com']
      );
      expect(user.rows).toHaveLength(1);
    });
  });
});
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_API.md, CLAUDE_DATA.md, CLAUDE_SECURITY.md

