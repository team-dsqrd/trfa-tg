# CLAUDE_API.md - API Design & Implementation Guide

## Purpose
Comprehensive guidelines for API design, implementation, and documentation including REST, GraphQL, versioning strategies, and API best practices.

**Load with**: `CLAUDE_CORE.md` + `domain/CLAUDE_BACKEND.md` (for backend context)

---

## Table of Contents
1. [REST API Design](#rest-api-design)
2. [GraphQL APIs](#graphql-apis)
3. [API Versioning](#api-versioning)
4. [Authentication & Security](#authentication--security)
5. [Rate Limiting & Throttling](#rate-limiting--throttling)
6. [API Documentation](#api-documentation)
7. [Error Handling](#error-handling)

---

## REST API Design

### Resource Naming
```yaml
best_practices:
  # Use nouns, not verbs
  good:
    - GET /api/users
    - GET /api/orders
    - POST /api/products
  
  bad:
    - GET /api/getUsers
    - POST /api/createOrder
  
  # Use plural nouns
  good:
    - GET /api/users/123
    - GET /api/products
  
  bad:
    - GET /api/user/123
    - GET /api/product
  
  # Hierarchical resources
  good:
    - GET /api/users/123/orders
    - GET /api/orders/456/items
  
  # Use query parameters for filtering
  good:
    - GET /api/products?category=electronics&sort=price
    - GET /api/users?role=admin&status=active
```

### HTTP Methods
```typescript
interface RESTEndpoints {
  // GET - Retrieve resources
  'GET /api/users': {
    description: 'List all users';
    response: User[];
    query: { page?: number; limit?: number; filter?: string };
  };
  
  'GET /api/users/:id': {
    description: 'Get a specific user';
    response: User;
    params: { id: string };
  };
  
  // POST - Create new resource
  'POST /api/users': {
    description: 'Create a new user';
    body: CreateUserDto;
    response: User;
    status: 201;
  };
  
  // PUT - Replace entire resource
  'PUT /api/users/:id': {
    description: 'Replace user completely';
    body: User;
    response: User;
  };
  
  // PATCH - Partial update
  'PATCH /api/users/:id': {
    description: 'Update specific fields';
    body: Partial<User>;
    response: User;
  };
  
  // DELETE - Remove resource
  'DELETE /api/users/:id': {
    description: 'Delete a user';
    response: { success: boolean };
    status: 204;
  };
}
```

### Response Structure
```typescript
// Success Response
interface SuccessResponse<T> {
  data: T;
  meta?: {
    timestamp: string;
    requestId: string;
  };
}

// List Response with Pagination
interface ListResponse<T> {
  data: T[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
  meta?: {
    timestamp: string;
    requestId: string;
  };
}

// Error Response
interface ErrorResponse {
  error: {
    code: string;
    message: string;
    details?: any;
    field?: string;
  };
  meta: {
    timestamp: string;
    requestId: string;
  };
}

// Implementation
app.get('/api/users', async (req, res) => {
  const page = parseInt(req.query.page as string) || 1;
  const limit = parseInt(req.query.limit as string) || 20;
  const offset = (page - 1) * limit;
  
  const users = await userService.findAll({ limit, offset });
  const total = await userService.count();
  
  res.json({
    data: users,
    pagination: {
      page,
      limit,
      total,
      totalPages: Math.ceil(total / limit)
    },
    meta: {
      timestamp: new Date().toISOString(),
      requestId: req.id
    }
  });
});
```

### Status Codes
```typescript
enum HttpStatus {
  // Success
  OK = 200,
  CREATED = 201,
  ACCEPTED = 202,
  NO_CONTENT = 204,
  
  // Client Errors
  BAD_REQUEST = 400,
  UNAUTHORIZED = 401,
  FORBIDDEN = 403,
  NOT_FOUND = 404,
  METHOD_NOT_ALLOWED = 405,
  CONFLICT = 409,
  UNPROCESSABLE_ENTITY = 422,
  TOO_MANY_REQUESTS = 429,
  
  // Server Errors
  INTERNAL_SERVER_ERROR = 500,
  NOT_IMPLEMENTED = 501,
  BAD_GATEWAY = 502,
  SERVICE_UNAVAILABLE = 503,
  GATEWAY_TIMEOUT = 504
}

// Usage
app.post('/api/users', async (req, res) => {
  try {
    const user = await userService.create(req.body);
    res.status(HttpStatus.CREATED).json({ data: user });
  } catch (error) {
    if (error instanceof ValidationError) {
      res.status(HttpStatus.BAD_REQUEST).json({
        error: {
          code: 'VALIDATION_ERROR',
          message: error.message,
          details: error.errors
        }
      });
    } else if (error instanceof ConflictError) {
      res.status(HttpStatus.CONFLICT).json({
        error: {
          code: 'CONFLICT',
          message: error.message
        }
      });
    } else {
      res.status(HttpStatus.INTERNAL_SERVER_ERROR).json({
        error: {
          code: 'INTERNAL_ERROR',
          message: 'An unexpected error occurred'
        }
      });
    }
  }
});
```

### HATEOAS (Hypermedia)
```typescript
interface HATEOASResponse<T> {
  data: T;
  links: {
    self: string;
    [key: string]: string;
  };
}

// Example
app.get('/api/users/:id', async (req, res) => {
  const user = await userService.findById(req.params.id);
  
  res.json({
    data: user,
    links: {
      self: `/api/users/${user.id}`,
      orders: `/api/users/${user.id}/orders`,
      profile: `/api/users/${user.id}/profile`,
      update: `/api/users/${user.id}`,
      delete: `/api/users/${user.id}`
    }
  });
});
```

---

## GraphQL APIs

### Schema Design
```graphql
# Types
type User {
  id: ID!
  email: String!
  username: String!
  profile: Profile
  orders(
    first: Int
    after: String
    status: OrderStatus
  ): OrderConnection!
  createdAt: DateTime!
}

type Profile {
  firstName: String
  lastName: String
  bio: String
  avatarUrl: String
}

type Order {
  id: ID!
  user: User!
  items: [OrderItem!]!
  total: Float!
  status: OrderStatus!
  createdAt: DateTime!
}

enum OrderStatus {
  PENDING
  PROCESSING
  SHIPPED
  DELIVERED
  CANCELLED
}

# Pagination
type OrderConnection {
  edges: [OrderEdge!]!
  pageInfo: PageInfo!
  totalCount: Int!
}

type OrderEdge {
  node: Order!
  cursor: String!
}

type PageInfo {
  hasNextPage: Boolean!
  hasPreviousPage: Boolean!
  startCursor: String
  endCursor: String
}

# Queries
type Query {
  user(id: ID!): User
  users(
    first: Int
    after: String
    filter: UserFilter
  ): UserConnection!
  
  order(id: ID!): Order
  orders(
    first: Int
    after: String
    status: OrderStatus
  ): OrderConnection!
}

# Mutations
type Mutation {
  createUser(input: CreateUserInput!): UserPayload!
  updateUser(id: ID!, input: UpdateUserInput!): UserPayload!
  deleteUser(id: ID!): DeletePayload!
  
  createOrder(input: CreateOrderInput!): OrderPayload!
  updateOrderStatus(id: ID!, status: OrderStatus!): OrderPayload!
}

# Input types
input CreateUserInput {
  email: String!
  username: String!
  password: String!
  profile: ProfileInput
}

input UpdateUserInput {
  email: String
  username: String
  profile: ProfileInput
}

input ProfileInput {
  firstName: String
  lastName: String
  bio: String
}

# Payload types
type UserPayload {
  user: User
  errors: [Error!]
}

type DeletePayload {
  success: Boolean!
  errors: [Error!]
}

type Error {
  field: String
  message: String!
  code: String!
}
```

### Resolvers
```typescript
const resolvers = {
  Query: {
    user: async (_parent, { id }, context) => {
      return context.dataSources.userAPI.findById(id);
    },
    
    users: async (_parent, { first, after, filter }, context) => {
      const result = await context.dataSources.userAPI.findAll({
        limit: first,
        cursor: after,
        filter
      });
      
      return {
        edges: result.users.map(user => ({
          node: user,
          cursor: user.id
        })),
        pageInfo: {
          hasNextPage: result.hasMore,
          hasPreviousPage: !!after,
          startCursor: result.users[0]?.id,
          endCursor: result.users[result.users.length - 1]?.id
        },
        totalCount: result.total
      };
    }
  },
  
  Mutation: {
    createUser: async (_parent, { input }, context) => {
      try {
        const user = await context.dataSources.userAPI.create(input);
        return {
          user,
          errors: []
        };
      } catch (error) {
        return {
          user: null,
          errors: [{
            field: error.field,
            message: error.message,
            code: error.code
          }]
        };
      }
    }
  },
  
  User: {
    // Field resolver for nested data
    orders: async (user, { first, after, status }, context) => {
      return context.dataSources.orderAPI.findByUserId(user.id, {
        limit: first,
        cursor: after,
        status
      });
    },
    
    profile: async (user, _args, context) => {
      return context.dataSources.profileAPI.findByUserId(user.id);
    }
  }
};
```

### DataLoader (N+1 Prevention)
```typescript
import DataLoader from 'dataloader';

class UserDataSource {
  private userLoader: DataLoader<string, User>;
  
  constructor(private db: Database) {
    this.userLoader = new DataLoader(async (ids) => {
      const users = await this.db.query(
        'SELECT * FROM users WHERE id = ANY($1)',
        [ids]
      );
      
      // Return in same order as ids
      const userMap = new Map(users.map(u => [u.id, u]));
      return ids.map(id => userMap.get(id) || null);
    });
  }
  
  async findById(id: string): Promise<User> {
    return this.userLoader.load(id);
  }
}

// Usage in resolver
const resolvers = {
  Order: {
    user: async (order, _args, context) => {
      // This will batch multiple user lookups
      return context.dataSources.userAPI.findById(order.userId);
    }
  }
};
```

---

## API Versioning

### URL Versioning
```typescript
// Version in URL path (recommended for breaking changes)
app.use('/api/v1', v1Router);
app.use('/api/v2', v2Router);

// V1 endpoint
v1Router.get('/users', async (req, res) => {
  const users = await userService.findAll();
  res.json(users);
});

// V2 endpoint (different structure)
v2Router.get('/users', async (req, res) => {
  const users = await userService.findAll();
  res.json({
    data: users,
    pagination: { /* ... */ }
  });
});
```

### Header Versioning
```typescript
// Version in Accept header
app.use((req, res, next) => {
  const version = req.headers['accept-version'] || 'v1';
  req.apiVersion = version;
  next();
});

app.get('/api/users', async (req, res) => {
  if (req.apiVersion === 'v2') {
    // V2 logic
  } else {
    // V1 logic
  }
});
```

### Deprecation Strategy
```typescript
// Deprecation warning header
app.use('/api/v1', (req, res, next) => {
  res.set('Deprecation', 'true');
  res.set('Sunset', 'Sat, 31 Dec 2025 23:59:59 GMT');
  res.set('Link', '</api/v2>; rel="successor-version"');
  next();
});

// Log deprecation usage
app.use('/api/v1', (req, res, next) => {
  logger.warn('V1 API usage', {
    endpoint: req.path,
    user: req.user?.id,
    timestamp: new Date()
  });
  next();
});
```

---

## Authentication & Security

### API Keys
```typescript
// Middleware
async function authenticateApiKey(req: Request, res: Response, next: NextFunction) {
  const apiKey = req.headers['x-api-key'];
  
  if (!apiKey) {
    return res.status(401).json({
      error: {
        code: 'MISSING_API_KEY',
        message: 'API key is required'
      }
    });
  }
  
  const client = await apiKeyService.validate(apiKey);
  
  if (!client) {
    return res.status(401).json({
      error: {
        code: 'INVALID_API_KEY',
        message: 'Invalid API key'
      }
    });
  }
  
  req.client = client;
  next();
}

// Apply to routes
app.use('/api', authenticateApiKey);
```

### OAuth 2.0
```typescript
// Token endpoint
app.post('/oauth/token', async (req, res) => {
  const { grant_type, code, client_id, client_secret } = req.body;
  
  if (grant_type === 'authorization_code') {
    // Validate authorization code
    const authCode = await oauthService.validateAuthCode(code);
    
    if (!authCode || authCode.clientId !== client_id) {
      return res.status(400).json({
        error: 'invalid_grant',
        error_description: 'Invalid authorization code'
      });
    }
    
    // Generate tokens
    const tokens = await oauthService.generateTokens(authCode.userId, client_id);
    
    res.json({
      access_token: tokens.accessToken,
      refresh_token: tokens.refreshToken,
      token_type: 'Bearer',
      expires_in: 3600
    });
  }
});

// Resource server
async function authenticateOAuth(req: Request, res: Response, next: NextFunction) {
  const authHeader = req.headers.authorization;
  
  if (!authHeader?.startsWith('Bearer ')) {
    return res.status(401).json({
      error: 'invalid_token',
      error_description: 'Missing or invalid authorization header'
    });
  }
  
  const token = authHeader.substring(7);
  
  try {
    const payload = await oauthService.verifyToken(token);
    req.user = payload;
    next();
  } catch (error) {
    res.status(401).json({
      error: 'invalid_token',
      error_description: 'Token is invalid or expired'
    });
  }
}
```

---

## Rate Limiting & Throttling

### Implementation
```typescript
import rateLimit from 'express-rate-limit';
import RedisStore from 'rate-limit-redis';

// Basic rate limiting
const limiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 100, // Limit each IP to 100 requests per windowMs
  message: {
    error: {
      code: 'RATE_LIMIT_EXCEEDED',
      message: 'Too many requests, please try again later'
    }
  },
  standardHeaders: true, // Return rate limit info in headers
  legacyHeaders: false
});

// Apply to all routes
app.use('/api', limiter);

// Tiered rate limiting based on API key
const tierLimits = {
  free: { windowMs: 60 * 1000, max: 10 },
  basic: { windowMs: 60 * 1000, max: 100 },
  premium: { windowMs: 60 * 1000, max: 1000 }
};

function createTieredLimiter(tier: string) {
  return rateLimit({
    ...tierLimits[tier],
    store: new RedisStore({
      client: redisClient,
      prefix: `rate-limit:${tier}:`
    }),
    keyGenerator: (req) => req.client.id
  });
}

// Usage
app.use('/api/free', createTieredLimiter('free'));
app.use('/api/premium', createTieredLimiter('premium'));
```

### Response Headers
```typescript
// Rate limit info in response headers
app.use((req, res, next) => {
  res.set('X-RateLimit-Limit', '100');
  res.set('X-RateLimit-Remaining', req.rateLimit.remaining.toString());
  res.set('X-RateLimit-Reset', req.rateLimit.resetTime.toISOString());
  next();
});
```

---

## API Documentation

### OpenAPI/Swagger
```yaml
openapi: 3.0.0
info:
  title: User API
  version: 1.0.0
  description: API for managing users

servers:
  - url: https://api.example.com/v1
    description: Production
  - url: https://staging-api.example.com/v1
    description: Staging

paths:
  /users:
    get:
      summary: List all users
      tags:
        - Users
      parameters:
        - name: page
          in: query
          schema:
            type: integer
            default: 1
        - name: limit
          in: query
          schema:
            type: integer
            default: 20
      responses:
        '200':
          description: Successful response
          content:
            application/json:
              schema:
                type: object
                properties:
                  data:
                    type: array
                    items:
                      $ref: '#/components/schemas/User'
                  pagination:
                    $ref: '#/components/schemas/Pagination'
    
    post:
      summary: Create a new user
      tags:
        - Users
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateUserRequest'
      responses:
        '201':
          description: User created
          content:
            application/json:
              schema:
                type: object
                properties:
                  data:
                    $ref: '#/components/schemas/User'

components:
  schemas:
    User:
      type: object
      properties:
        id:
          type: string
          format: uuid
        email:
          type: string
          format: email
        username:
          type: string
        createdAt:
          type: string
          format: date-time
    
    CreateUserRequest:
      type: object
      required:
        - email
        - username
        - password
      properties:
        email:
          type: string
          format: email
        username:
          type: string
          minLength: 3
          maxLength: 50
        password:
          type: string
          minLength: 8
    
    Pagination:
      type: object
      properties:
        page:
          type: integer
        limit:
          type: integer
        total:
          type: integer
        totalPages:
          type: integer

  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT

security:
  - BearerAuth: []
```

---

## Error Handling

### Standard Error Format
```typescript
interface APIError {
  error: {
    code: string;
    message: string;
    details?: any;
    field?: string;
    trace?: string; // Only in development
  };
  meta: {
    timestamp: string;
    requestId: string;
    path: string;
  };
}

// Error handler
function apiErrorHandler(
  error: Error,
  req: Request,
  res: Response,
  next: NextFunction
) {
  const errorResponse: APIError = {
    error: {
      code: 'INTERNAL_ERROR',
      message: 'An unexpected error occurred'
    },
    meta: {
      timestamp: new Date().toISOString(),
      requestId: req.id,
      path: req.path
    }
  };
  
  // Development mode - include stack trace
  if (process.env.NODE_ENV === 'development') {
    errorResponse.error.trace = error.stack;
  }
  
  res.status(500).json(errorResponse);
}
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_BACKEND.md, CLAUDE_SECURITY.md, CLAUDE_TESTING.md

