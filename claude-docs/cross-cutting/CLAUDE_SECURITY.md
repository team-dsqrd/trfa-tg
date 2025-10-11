# CLAUDE_SECURITY.md - Security Best Practices

## Purpose
Comprehensive security guidelines for application development including Zero Trust, vulnerability scanning, and compliance frameworks.

**Load with**: `CLAUDE_CORE.md` + relevant domain file

---

## Table of Contents
1. [Zero Trust Architecture](#zero-trust-architecture)
2. [Authentication & Authorization](#authentication--authorization)
3. [Data Protection](#data-protection)
4. [API Security](#api-security)
5. [Vulnerability Management](#vulnerability-management)
6. [Compliance & Auditing](#compliance--auditing)

---

## Zero Trust Architecture

### Core Principles
```yaml
zero_trust:
  principles:
    - "Never trust, always verify"
    - "Assume breach"
    - "Verify explicitly"
    - "Use least privilege access"
    - "Segment access"
    - "Monitor and log everything"
  
  implementation:
    identity: "Strong authentication for all"
    devices: "Device health verification"
    network: "Micro-segmentation"
    data: "Encryption everywhere"
    applications: "Secure by design"
```

### Identity Verification
```typescript
// Multi-factor authentication
class MFAService {
  async generateTOTP(userId: string): Promise<string> {
    const secret = speakeasy.generateSecret({
      name: `App (${userId})`,
      length: 32
    });
    
    await this.storeSecret(userId, secret.base32);
    
    return QRCode.toDataURL(secret.otpauth_url);
  }
  
  async verifyTOTP(userId: string, token: string): Promise<boolean> {
    const secret = await this.getSecret(userId);
    
    return speakeasy.totp.verify({
      secret,
      encoding: 'base32',
      token,
      window: 2  // Allow 2 time steps before/after
    });
  }
  
  async generateBackupCodes(userId: string): Promise<string[]> {
    const codes = Array.from({ length: 10 }, () =>
      crypto.randomBytes(4).toString('hex').toUpperCase()
    );
    
    const hashedCodes = await Promise.all(
      codes.map(code => bcrypt.hash(code, 10))
    );
    
    await this.storeBackupCodes(userId, hashedCodes);
    
    return codes;
  }
}
```

---

## Authentication & Authorization

### Secure Password Handling
```typescript
import bcrypt from 'bcrypt';
import zxcvbn from 'zxcvbn';

class PasswordService {
  private readonly SALT_ROUNDS = 12;
  private readonly MIN_STRENGTH = 3;  // zxcvbn score (0-4)
  
  async hash(password: string): Promise<string> {
    // Validate strength first
    this.validateStrength(password);
    
    // Hash with bcrypt
    return bcrypt.hash(password, this.SALT_ROUNDS);
  }
  
  async verify(password: string, hash: string): Promise<boolean> {
    return bcrypt.compare(password, hash);
  }
  
  validateStrength(password: string): void {
    const result = zxcvbn(password);
    
    if (result.score < this.MIN_STRENGTH) {
      throw new Error(
        `Password too weak. Suggestions: ${result.feedback.suggestions.join(', ')}`
      );
    }
    
    // Additional requirements
    if (password.length < 12) {
      throw new Error('Password must be at least 12 characters');
    }
    
    if (!/[A-Z]/.test(password)) {
      throw new Error('Password must contain uppercase letters');
    }
    
    if (!/[a-z]/.test(password)) {
      throw new Error('Password must contain lowercase letters');
    }
    
    if (!/[0-9]/.test(password)) {
      throw new Error('Password must contain numbers');
    }
    
    if (!/[^A-Za-z0-9]/.test(password)) {
      throw new Error('Password must contain special characters');
    }
  }
  
  async checkCompromised(password: string): Promise<boolean> {
    // Check against haveibeenpwned API
    const sha1 = crypto.createHash('sha1').update(password).digest('hex').toUpperCase();
    const prefix = sha1.substring(0, 5);
    const suffix = sha1.substring(5);
    
    const response = await fetch(`https://api.pwnedpasswords.com/range/${prefix}`);
    const hashes = await response.text();
    
    return hashes.includes(suffix);
  }
}
```

### JWT Security
```typescript
interface JWTConfig {
  accessTokenExpiry: string;
  refreshTokenExpiry: string;
  issuer: string;
  audience: string;
}

class JWTService {
  constructor(
    private privateKey: string,
    private publicKey: string,
    private config: JWTConfig
  ) {}
  
  generateAccessToken(userId: string, roles: string[]): string {
    return jwt.sign(
      {
        sub: userId,
        roles,
        type: 'access',
        iat: Math.floor(Date.now() / 1000),
        jti: crypto.randomUUID()  // Unique token ID
      },
      this.privateKey,
      {
        algorithm: 'RS256',
        expiresIn: this.config.accessTokenExpiry,
        issuer: this.config.issuer,
        audience: this.config.audience
      }
    );
  }
  
  generateRefreshToken(userId: string): string {
    const tokenId = crypto.randomUUID();
    
    // Store token ID for revocation
    this.storeRefreshToken(userId, tokenId);
    
    return jwt.sign(
      {
        sub: userId,
        type: 'refresh',
        jti: tokenId
      },
      this.privateKey,
      {
        algorithm: 'RS256',
        expiresIn: this.config.refreshTokenExpiry,
        issuer: this.config.issuer,
        audience: this.config.audience
      }
    );
  }
  
  async verify(token: string): Promise<any> {
    try {
      const decoded = jwt.verify(token, this.publicKey, {
        algorithms: ['RS256'],
        issuer: this.config.issuer,
        audience: this.config.audience
      });
      
      // Check if token is revoked
      if (await this.isRevoked(decoded.jti)) {
        throw new Error('Token has been revoked');
      }
      
      return decoded;
    } catch (error) {
      throw new Error('Invalid or expired token');
    }
  }
  
  async revoke(tokenId: string): Promise<void> {
    await this.redis.setex(
      `revoked:${tokenId}`,
      86400 * 30,  // 30 days
      '1'
    );
  }
  
  private async isRevoked(tokenId: string): Promise<boolean> {
    const result = await this.redis.get(`revoked:${tokenId}`);
    return result === '1';
  }
}
```

---

## Data Protection

### Encryption at Rest
```typescript
class EncryptionService {
  private algorithm = 'aes-256-gcm';
  
  encrypt(plaintext: string, key: Buffer): EncryptedData {
    // Generate random IV
    const iv = crypto.randomBytes(16);
    
    // Create cipher
    const cipher = crypto.createCipheriv(this.algorithm, key, iv);
    
    // Encrypt
    let encrypted = cipher.update(plaintext, 'utf8', 'hex');
    encrypted += cipher.final('hex');
    
    // Get auth tag
    const authTag = cipher.getAuthTag();
    
    return {
      encrypted,
      iv: iv.toString('hex'),
      authTag: authTag.toString('hex')
    };
  }
  
  decrypt(encryptedData: EncryptedData, key: Buffer): string {
    const decipher = crypto.createDecipheriv(
      this.algorithm,
      key,
      Buffer.from(encryptedData.iv, 'hex')
    );
    
    decipher.setAuthTag(Buffer.from(encryptedData.authTag, 'hex'));
    
    let decrypted = decipher.update(encryptedData.encrypted, 'hex', 'utf8');
    decrypted += decipher.final('utf8');
    
    return decrypted;
  }
}

// Database field encryption
class EncryptedField {
  constructor(private encryptionService: EncryptionService) {}
  
  async toDatabase(value: string): Promise<string> {
    const key = await this.getEncryptionKey();
    const encrypted = this.encryptionService.encrypt(value, key);
    return JSON.stringify(encrypted);
  }
  
  async fromDatabase(value: string): Promise<string> {
    const encrypted = JSON.parse(value);
    const key = await this.getEncryptionKey();
    return this.encryptionService.decrypt(encrypted, key);
  }
}
```

### Data Masking
```typescript
class DataMaskingService {
  maskEmail(email: string): string {
    const [local, domain] = email.split('@');
    const masked = local.charAt(0) + '*'.repeat(local.length - 2) + local.charAt(local.length - 1);
    return `${masked}@${domain}`;
  }
  
  maskCreditCard(cardNumber: string): string {
    const clean = cardNumber.replace(/\s/g, '');
    return '*'.repeat(clean.length - 4) + clean.slice(-4);
  }
  
  maskSSN(ssn: string): string {
    const clean = ssn.replace(/-/g, '');
    return 'XXX-XX-' + clean.slice(-4);
  }
  
  maskPII(data: any): any {
    const masked = { ...data };
    
    if (masked.email) masked.email = this.maskEmail(masked.email);
    if (masked.creditCard) masked.creditCard = this.maskCreditCard(masked.creditCard);
    if (masked.ssn) masked.ssn = this.maskSSN(masked.ssn);
    
    return masked;
  }
}
```

---

## API Security

### Rate Limiting
```typescript
class RateLimiter {
  constructor(private redis: Redis) {}
  
  async checkLimit(
    key: string,
    limit: number,
    window: number  // seconds
  ): Promise<{ allowed: boolean; remaining: number; reset: number }> {
    const now = Date.now();
    const windowKey = `rate:${key}:${Math.floor(now / (window * 1000))}`;
    
    const count = await this.redis.incr(windowKey);
    
    if (count === 1) {
      await this.redis.expire(windowKey, window);
    }
    
    const allowed = count <= limit;
    const remaining = Math.max(0, limit - count);
    const reset = Math.ceil(now / (window * 1000)) * window;
    
    return { allowed, remaining, reset };
  }
}

// Middleware
function rateLimitMiddleware(
  limiter: RateLimiter,
  limit: number = 100,
  window: number = 60
) {
  return async (req: Request, res: Response, next: NextFunction) => {
    const key = req.ip || req.headers['x-forwarded-for'];
    
    const result = await limiter.checkLimit(key, limit, window);
    
    res.setHeader('X-RateLimit-Limit', limit);
    res.setHeader('X-RateLimit-Remaining', result.remaining);
    res.setHeader('X-RateLimit-Reset', result.reset);
    
    if (!result.allowed) {
      return res.status(429).json({
        error: 'Too many requests',
        retryAfter: result.reset - Math.floor(Date.now() / 1000)
      });
    }
    
    next();
  };
}
```

### Input Validation & Sanitization
```typescript
import validator from 'validator';
import DOMPurify from 'isomorphic-dompurify';

class InputValidator {
  sanitizeString(input: string): string {
    return validator.escape(validator.trim(input));
  }
  
  sanitizeHTML(html: string): string {
    return DOMPurify.sanitize(html, {
      ALLOWED_TAGS: ['b', 'i', 'em', 'strong', 'a', 'p'],
      ALLOWED_ATTR: ['href']
    });
  }
  
  validateEmail(email: string): boolean {
    return validator.isEmail(email);
  }
  
  validateURL(url: string): boolean {
    return validator.isURL(url, {
      protocols: ['http', 'https'],
      require_protocol: true
    });
  }
  
  preventSQLInjection(input: string): boolean {
    const sqlPatterns = [
      /(\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE)\b)/i,
      /(--|\;|\/\*|\*\/)/
    ];
    
    return !sqlPatterns.some(pattern => pattern.test(input));
  }
  
  preventXSS(input: string): boolean {
    const xssPatterns = [
      /<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi,
      /javascript:/gi,
      /on\w+\s*=/gi
    ];
    
    return !xssPatterns.some(pattern => pattern.test(input));
  }
}
```

### CORS Configuration
```typescript
const corsOptions = {
  origin: (origin: string, callback: Function) => {
    const allowedOrigins = [
      'https://app.example.com',
      'https://admin.example.com'
    ];
    
    if (!origin || allowedOrigins.includes(origin)) {
      callback(null, true);
    } else {
      callback(new Error('Not allowed by CORS'));
    }
  },
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
  allowedHeaders: ['Content-Type', 'Authorization'],
  exposedHeaders: ['X-Total-Count', 'X-Page'],
  maxAge: 86400  // 24 hours
};

app.use(cors(corsOptions));
```

---

## Vulnerability Management

### Dependency Scanning
```yaml
# .github/workflows/security-scan.yml
name: Security Scan

on:
  push:
    branches: [main, develop]
  schedule:
    - cron: '0 0 * * 0'  # Weekly

jobs:
  dependency-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Run Snyk scan
        uses: snyk/actions/node@master
        env:
          SNYK_TOKEN: ${{ secrets.SNYK_TOKEN }}
        with:
          args: --severity-threshold=high
      
      - name: Run npm audit
        run: npm audit --production --audit-level=moderate
      
      - name: Check for outdated packages
        run: npm outdated || true
```

### Security Headers
```typescript
import helmet from 'helmet';

app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      scriptSrc: ["'self'", "'unsafe-inline'"],
      styleSrc: ["'self'", "'unsafe-inline'"],
      imgSrc: ["'self'", "data:", "https:"],
      connectSrc: ["'self'", "https://api.example.com"],
      fontSrc: ["'self'"],
      objectSrc: ["'none'"],
      mediaSrc: ["'self'"],
      frameSrc: ["'none'"]
    }
  },
  hsts: {
    maxAge: 31536000,
    includeSubDomains: true,
    preload: true
  },
  frameguard: {
    action: 'deny'
  },
  noSniff: true,
  referrerPolicy: {
    policy: 'strict-origin-when-cross-origin'
  }
}));

// Additional security headers
app.use((req, res, next) => {
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('X-Frame-Options', 'DENY');
  res.setHeader('X-XSS-Protection', '1; mode=block');
  res.setHeader('Permissions-Policy', 'geolocation=(), microphone=(), camera=()');
  next();
});
```

---

## Compliance & Auditing

### Audit Logging
```typescript
class AuditLogger {
  async log(event: AuditEvent): Promise<void> {
    const auditRecord = {
      timestamp: new Date().toISOString(),
      userId: event.userId,
      action: event.action,
      resource: event.resource,
      resourceId: event.resourceId,
      changes: event.changes,
      ipAddress: event.ipAddress,
      userAgent: event.userAgent,
      status: event.status,
      error: event.error
    };
    
    // Store in audit table
    await this.db.query(
      'INSERT INTO audit_log (data) VALUES ($1)',
      [auditRecord]
    );
    
    // Also send to logging service
    logger.info('Audit event', auditRecord);
  }
}

// Middleware for automatic audit logging
function auditMiddleware(action: string) {
  return async (req: Request, res: Response, next: NextFunction) => {
    const originalSend = res.send;
    
    res.send = function(data: any) {
      auditLogger.log({
        userId: req.user?.id,
        action,
        resource: req.path,
        resourceId: req.params.id,
        ipAddress: req.ip,
        userAgent: req.headers['user-agent'],
        status: res.statusCode >= 400 ? 'failed' : 'success'
      });
      
      return originalSend.call(this, data);
    };
    
    next();
  };
}
```

### GDPR Compliance
```typescript
class GDPRService {
  async exportUserData(userId: string): Promise<any> {
    // Collect all user data
    const user = await this.userRepo.findById(userId);
    const orders = await this.orderRepo.findByUserId(userId);
    const payments = await this.paymentRepo.findByUserId(userId);
    
    return {
      user: this.maskSensitiveData(user),
      orders,
      payments: payments.map(p => this.maskPaymentData(p)),
      exported_at: new Date().toISOString()
    };
  }
  
  async deleteUserData(userId: string): Promise<void> {
    // Soft delete or anonymize
    await this.db.transaction(async (trx) => {
      await trx.query('UPDATE users SET email = $1, deleted_at = NOW() WHERE id = $2', 
        [`deleted-${userId}@anonymized.local`, userId]);
      
      await trx.query('UPDATE orders SET user_id = NULL WHERE user_id = $1', [userId]);
      
      // Log deletion for compliance
      await this.auditLogger.log({
        userId,
        action: 'GDPR_DELETE',
        resource: 'user_data',
        status: 'success'
      });
    });
  }
}
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_BACKEND.md, CLAUDE_API.md, CLAUDE_DEVOPS.md

