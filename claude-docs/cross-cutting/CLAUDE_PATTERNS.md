# CLAUDE_PATTERNS.md - Design Patterns & Anti-Patterns

## Purpose
Reusable design patterns and common anti-patterns to avoid in software development.

**Load with**: `CLAUDE_CORE.md`

---

## Creational Patterns

### Singleton
```typescript
class DatabaseConnection {
  private static instance: DatabaseConnection;
  private connection: any;
  
  private constructor() {
    this.connection = this.createConnection();
  }
  
  static getInstance(): DatabaseConnection {
    if (!DatabaseConnection.instance) {
      DatabaseConnection.instance = new DatabaseConnection();
    }
    return DatabaseConnection.instance;
  }
  
  getConnection() {
    return this.connection;
  }
}
```

### Factory
```typescript
interface Product {
  operation(): string;
}

class ConcreteProductA implements Product {
  operation(): string {
    return 'Result of ProductA';
  }
}

class ConcreteProductB implements Product {
  operation(): string {
    return 'Result of ProductB';
  }
}

class ProductFactory {
  static createProduct(type: string): Product {
    switch (type) {
      case 'A':
        return new ConcreteProductA();
      case 'B':
        return new ConcreteProductB();
      default:
        throw new Error('Invalid product type');
    }
  }
}
```

### Builder
```typescript
class QueryBuilder {
  private query: string[] = [];
  private params: any[] = [];
  
  select(...columns: string[]): this {
    this.query.push(`SELECT ${columns.join(', ')}`);
    return this;
  }
  
  from(table: string): this {
    this.query.push(`FROM ${table}`);
    return this;
  }
  
  where(condition: string, ...params: any[]): this {
    this.query.push(`WHERE ${condition}`);
    this.params.push(...params);
    return this;
  }
  
  orderBy(column: string, direction: 'ASC' | 'DESC' = 'ASC'): this {
    this.query.push(`ORDER BY ${column} ${direction}`);
    return this;
  }
  
  limit(limit: number): this {
    this.query.push(`LIMIT $${this.params.length + 1}`);
    this.params.push(limit);
    return this;
  }
  
  build(): { sql: string; params: any[] } {
    return {
      sql: this.query.join(' '),
      params: this.params
    };
  }
}

// Usage
const { sql, params } = new QueryBuilder()
  .select('id', 'name', 'email')
  .from('users')
  .where('age > $1', 18)
  .orderBy('created_at', 'DESC')
  .limit(10)
  .build();
```

---

## Structural Patterns

### Adapter
```typescript
// Legacy interface
interface LegacyPaymentGateway {
  processPayment(amount: number, cardNumber: string): void;
}

// Modern interface
interface ModernPaymentProcessor {
  charge(paymentDetails: PaymentDetails): Promise<PaymentResult>;
}

// Adapter
class PaymentAdapter implements ModernPaymentProcessor {
  constructor(private legacyGateway: LegacyPaymentGateway) {}
  
  async charge(paymentDetails: PaymentDetails): Promise<PaymentResult> {
    try {
      this.legacyGateway.processPayment(
        paymentDetails.amount,
        paymentDetails.cardNumber
      );
      return { success: true, transactionId: 'legacy-id' };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }
}
```

### Decorator
```typescript
interface Coffee {
  cost(): number;
  description(): string;
}

class SimpleCoffee implements Coffee {
  cost(): number {
    return 2;
  }
  
  description(): string {
    return 'Simple coffee';
  }
}

class MilkDecorator implements Coffee {
  constructor(private coffee: Coffee) {}
  
  cost(): number {
    return this.coffee.cost() + 0.5;
  }
  
  description(): string {
    return this.coffee.description() + ', milk';
  }
}

class SugarDecorator implements Coffee {
  constructor(private coffee: Coffee) {}
  
  cost(): number {
    return this.coffee.cost() + 0.2;
  }
  
  description(): string {
    return this.coffee.description() + ', sugar';
  }
}

// Usage
let coffee = new SimpleCoffee();
coffee = new MilkDecorator(coffee);
coffee = new SugarDecorator(coffee);

console.log(coffee.description()); // "Simple coffee, milk, sugar"
console.log(coffee.cost()); // 2.7
```

### Proxy
```typescript
interface DataService {
  getData(id: string): Promise<any>;
}

class RealDataService implements DataService {
  async getData(id: string): Promise<any> {
    // Expensive operation
    const data = await database.query('SELECT * FROM data WHERE id = $1', [id]);
    return data;
  }
}

class CachingProxy implements DataService {
  private cache: Map<string, any> = new Map();
  
  constructor(private realService: RealDataService) {}
  
  async getData(id: string): Promise<any> {
    if (this.cache.has(id)) {
      console.log('Returning cached data');
      return this.cache.get(id);
    }
    
    const data = await this.realService.getData(id);
    this.cache.set(id, data);
    return data;
  }
}
```

---

## Behavioral Patterns

### Observer
```typescript
interface Observer {
  update(data: any): void;
}

class Subject {
  private observers: Observer[] = [];
  
  attach(observer: Observer): void {
    this.observers.push(observer);
  }
  
  detach(observer: Observer): void {
    const index = this.observers.indexOf(observer);
    if (index > -1) {
      this.observers.splice(index, 1);
    }
  }
  
  notify(data: any): void {
    for (const observer of this.observers) {
      observer.update(data);
    }
  }
}

class EmailObserver implements Observer {
  update(data: any): void {
    console.log('Sending email notification:', data);
  }
}

class SMSObserver implements Observer {
  update(data: any): void {
    console.log('Sending SMS notification:', data);
  }
}

// Usage
const subject = new Subject();
subject.attach(new EmailObserver());
subject.attach(new SMSObserver());
subject.notify({ message: 'New order received' });
```

### Strategy
```typescript
interface PaymentStrategy {
  pay(amount: number): void;
}

class CreditCardStrategy implements PaymentStrategy {
  constructor(
    private cardNumber: string,
    private cvv: string
  ) {}
  
  pay(amount: number): void {
    console.log(`Paid $${amount} using credit card ${this.cardNumber}`);
  }
}

class PayPalStrategy implements PaymentStrategy {
  constructor(private email: string) {}
  
  pay(amount: number): void {
    console.log(`Paid $${amount} using PayPal account ${this.email}`);
  }
}

class PaymentContext {
  constructor(private strategy: PaymentStrategy) {}
  
  setStrategy(strategy: PaymentStrategy): void {
    this.strategy = strategy;
  }
  
  executePayment(amount: number): void {
    this.strategy.pay(amount);
  }
}

// Usage
const payment = new PaymentContext(
  new CreditCardStrategy('1234-5678-9012-3456', '123')
);
payment.executePayment(100);

payment.setStrategy(new PayPalStrategy('user@example.com'));
payment.executePayment(50);
```

### Chain of Responsibility
```typescript
abstract class Handler {
  private nextHandler: Handler | null = null;
  
  setNext(handler: Handler): Handler {
    this.nextHandler = handler;
    return handler;
  }
  
  handle(request: any): any {
    if (this.nextHandler) {
      return this.nextHandler.handle(request);
    }
    return null;
  }
}

class ValidationHandler extends Handler {
  handle(request: any): any {
    if (!request.email || !request.password) {
      return { error: 'Invalid input' };
    }
    return super.handle(request);
  }
}

class AuthenticationHandler extends Handler {
  handle(request: any): any {
    // Authenticate user
    if (request.email !== 'valid@example.com') {
      return { error: 'Authentication failed' };
    }
    return super.handle(request);
  }
}

class AuthorizationHandler extends Handler {
  handle(request: any): any {
    // Check permissions
    if (!request.hasPermission) {
      return { error: 'Unauthorized' };
    }
    return { success: true };
  }
}

// Usage
const handler = new ValidationHandler();
handler
  .setNext(new AuthenticationHandler())
  .setNext(new AuthorizationHandler());

const result = handler.handle({
  email: 'valid@example.com',
  password: 'pass123',
  hasPermission: true
});
```

---

## Architectural Patterns

### Repository Pattern
```typescript
interface IRepository<T> {
  findById(id: string): Promise<T | null>;
  findAll(filters?: any): Promise<T[]>;
  create(entity: T): Promise<T>;
  update(id: string, entity: Partial<T>): Promise<T>;
  delete(id: string): Promise<void>;
}

class UserRepository implements IRepository<User> {
  async findById(id: string): Promise<User | null> {
    const result = await db.query('SELECT * FROM users WHERE id = $1', [id]);
    return result.rows[0] || null;
  }
  
  async findAll(filters?: any): Promise<User[]> {
    let query = 'SELECT * FROM users';
    const params: any[] = [];
    
    if (filters?.email) {
      params.push(filters.email);
      query += ` WHERE email = $${params.length}`;
    }
    
    const result = await db.query(query, params);
    return result.rows;
  }
  
  async create(user: User): Promise<User> {
    const result = await db.query(
      'INSERT INTO users (email, username) VALUES ($1, $2) RETURNING *',
      [user.email, user.username]
    );
    return result.rows[0];
  }
  
  async update(id: string, updates: Partial<User>): Promise<User> {
    const result = await db.query(
      'UPDATE users SET username = $1 WHERE id = $2 RETURNING *',
      [updates.username, id]
    );
    return result.rows[0];
  }
  
  async delete(id: string): Promise<void> {
    await db.query('DELETE FROM users WHERE id = $1', [id]);
  }
}
```

### Service Layer Pattern
```typescript
class UserService {
  constructor(
    private userRepo: IRepository<User>,
    private emailService: EmailService,
    private cacheService: CacheService
  ) {}
  
  async getUser(id: string): Promise<User> {
    // Check cache first
    const cached = await this.cacheService.get(`user:${id}`);
    if (cached) return cached;
    
    // Get from database
    const user = await this.userRepo.findById(id);
    if (!user) {
      throw new NotFoundError('User not found');
    }
    
    // Cache result
    await this.cacheService.set(`user:${id}`, user, 3600);
    
    return user;
  }
  
  async createUser(dto: CreateUserDto): Promise<User> {
    // Business logic
    const existingUser = await this.userRepo.findAll({ email: dto.email });
    if (existingUser.length > 0) {
      throw new ConflictError('Email already exists');
    }
    
    const user = await this.userRepo.create(dto);
    await this.emailService.sendWelcomeEmail(user);
    
    return user;
  }
}
```

---

## Anti-Patterns to Avoid

### God Object
```typescript
// ❌ BAD - God object doing everything
class UserManager {
  createUser() {}
  deleteUser() {}
  updateUser() {}
  sendEmail() {}
  validateEmail() {}
  hashPassword() {}
  generateToken() {}
  logActivity() {}
  checkPermissions() {}
  // ... 50 more methods
}

// ✅ GOOD - Separation of concerns
class UserService {
  constructor(
    private userRepo: UserRepository,
    private emailService: EmailService,
    private authService: AuthService,
    private auditService: AuditService
  ) {}
  
  async createUser(dto: CreateUserDto): Promise<User> {
    const user = await this.userRepo.create(dto);
    await this.emailService.sendWelcomeEmail(user);
    await this.auditService.log('USER_CREATED', user.id);
    return user;
  }
}
```

### Spaghetti Code
```typescript
// ❌ BAD - Tangled dependencies
function processOrder(order) {
  if (order.status === 'pending') {
    if (order.items.length > 0) {
      let total = 0;
      for (let item of order.items) {
        if (item.price > 0) {
          total += item.price * item.quantity;
          if (item.discount) {
            total -= item.discount;
          }
        }
      }
      if (total > 100) {
        order.shippingCost = 0;
      }
      // ... more nested logic
    }
  }
}

// ✅ GOOD - Clean, testable functions
class OrderProcessor {
  calculateTotal(items: OrderItem[]): number {
    return items.reduce((sum, item) => 
      sum + this.calculateItemTotal(item), 0
    );
  }
  
  calculateItemTotal(item: OrderItem): number {
    const baseTotal = item.price * item.quantity;
    return baseTotal - (item.discount || 0);
  }
  
  calculateShipping(total: number): number {
    return total > 100 ? 0 : 10;
  }
  
  process(order: Order): ProcessedOrder {
    if (order.status !== 'pending') {
      throw new Error('Order must be pending');
    }
    
    const total = this.calculateTotal(order.items);
    const shipping = this.calculateShipping(total);
    
    return {
      ...order,
      total,
      shipping,
      grandTotal: total + shipping
    };
  }
}
```

### Magic Numbers
```typescript
// ❌ BAD
if (user.age > 18 && user.accountBalance < 1000) {
  applyDiscount(0.15);
}

// ✅ GOOD
const MINIMUM_AGE = 18;
const LOW_BALANCE_THRESHOLD = 1000;
const STUDENT_DISCOUNT = 0.15;

if (user.age > MINIMUM_AGE && user.accountBalance < LOW_BALANCE_THRESHOLD) {
  applyDiscount(STUDENT_DISCOUNT);
}
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_STANDARDS.md, CLAUDE_BACKEND.md

