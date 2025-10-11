# CLAUDE_AGENTS.md - AI Agent Orchestration

## Purpose
Framework for AI agent coordination, automation workflows, and multi-agent systems.

**Load with**: `CLAUDE_CORE.md`

---

## Agent Architecture

### Core Agent Types

```yaml
agents:
  design_review:
    model: claude-3-sonnet
    specialty: UI/UX validation
    priority: critical-for-visual-changes
    triggers:
      - '*.{tsx,jsx,css,scss}'
      - 'ui-change label'
    
  code_quality:
    model: claude-3-sonnet
    specialty: Static analysis, patterns
    priority: high
    triggers:
      - 'pull_request'
      - '*.{ts,js,py}'
    
  security:
    model: claude-3-sonnet
    specialty: Vulnerability scanning
    priority: critical
    triggers:
      - 'pull_request'
      - 'dependencies changed'
    
  testing:
    model: claude-3-sonnet
    specialty: Test generation
    priority: medium
    triggers:
      - 'new feature'
      - 'test coverage < 85%'
    
  documentation:
    model: claude-3-sonnet
    specialty: Doc generation
    priority: low
    triggers:
      - 'API changes'
      - 'missing docs'
```

### Agent Communication Protocol

```typescript
interface AgentMessage {
  id: string;
  from: string;
  to: string | string[];
  type: 'request' | 'response' | 'broadcast';
  priority: 'low' | 'medium' | 'high' | 'critical';
  payload: any;
  timestamp: Date;
  correlationId?: string;
}

class AgentCommunicationBus {
  private subscribers: Map<string, Set<Agent>> = new Map();
  private messageQueue: AgentMessage[] = [];
  
  subscribe(topic: string, agent: Agent): void {
    if (!this.subscribers.has(topic)) {
      this.subscribers.set(topic, new Set());
    }
    this.subscribers.get(topic)!.add(agent);
  }
  
  publish(topic: string, message: AgentMessage): void {
    const subscribers = this.subscribers.get(topic);
    if (subscribers) {
      // Sort by priority
      const sortedAgents = Array.from(subscribers).sort(
        (a, b) => this.getPriorityValue(b.priority) - this.getPriorityValue(a.priority)
      );
      
      for (const agent of sortedAgents) {
        agent.receive(message);
      }
    }
  }
  
  private getPriorityValue(priority: string): number {
    const values = { critical: 4, high: 3, medium: 2, low: 1 };
    return values[priority] || 0;
  }
}
```

---

## Agent Implementation

### Base Agent Class

```typescript
abstract class BaseAgent {
  constructor(
    protected name: string,
    protected priority: string,
    protected bus: AgentCommunicationBus
  ) {
    this.initialize();
  }
  
  abstract async process(input: any): Promise<AgentResult>;
  
  protected initialize(): void {
    this.bus.subscribe(this.name, this);
  }
  
  async receive(message: AgentMessage): Promise<void> {
    try {
      const result = await this.process(message.payload);
      
      if (message.type === 'request') {
        this.respond(message.from, result);
      }
    } catch (error) {
      this.handleError(error, message);
    }
  }
  
  protected respond(to: string, result: AgentResult): void {
    this.bus.publish(to, {
      id: crypto.randomUUID(),
      from: this.name,
      to,
      type: 'response',
      priority: this.priority,
      payload: result,
      timestamp: new Date()
    });
  }
  
  protected broadcast(topic: string, data: any): void {
    this.bus.publish(topic, {
      id: crypto.randomUUID(),
      from: this.name,
      to: topic,
      type: 'broadcast',
      priority: this.priority,
      payload: data,
      timestamp: new Date()
    });
  }
  
  protected handleError(error: Error, message: AgentMessage): void {
    console.error(`Error in agent ${this.name}:`, error);
    this.broadcast('error', {
      agent: this.name,
      error: error.message,
      originalMessage: message
    });
  }
}
```

### Design Review Agent

```typescript
class DesignReviewAgent extends BaseAgent {
  private phases = [
    'preparation',
    'interaction',
    'responsiveness',
    'visual-polish',
    'accessibility',
    'robustness',
    'code-health',
    'content-console'
  ];
  
  async process(input: DesignReviewInput): Promise<AgentResult> {
    const results = [];
    
    for (const phase of this.phases) {
      const phaseResult = await this.executePhase(phase, input);
      results.push(phaseResult);
      
      // Stop if critical issues found
      if (phaseResult.blockers.length > 0) {
        break;
      }
    }
    
    return {
      agent: this.name,
      status: this.determineStatus(results),
      findings: this.categorizeFindings(results),
      recommendations: this.generateRecommendations(results)
    };
  }
  
  private async executePhase(
    phase: string,
    input: DesignReviewInput
  ): Promise<PhaseResult> {
    switch (phase) {
      case 'interaction':
        return this.checkInteractions(input);
      case 'responsiveness':
        return this.checkResponsiveness(input);
      case 'accessibility':
        return this.checkAccessibility(input);
      // ... other phases
    }
  }
  
  private async checkInteractions(input: DesignReviewInput): Promise<PhaseResult> {
    const issues = [];
    
    // Check hover states
    if (!input.hasHoverStates) {
      issues.push({
        severity: 'high',
        message: 'Missing hover states for interactive elements'
      });
    }
    
    // Check focus states
    if (!input.hasFocusStates) {
      issues.push({
        severity: 'blocker',
        message: 'Missing keyboard focus indicators'
      });
    }
    
    return { phase: 'interaction', issues };
  }
  
  private async checkResponsiveness(input: DesignReviewInput): Promise<PhaseResult> {
    const viewports = [
      { name: 'mobile', width: 375 },
      { name: 'tablet', width: 768 },
      { name: 'desktop', width: 1440 }
    ];
    
    const issues = [];
    
    for (const viewport of viewports) {
      const result = await this.testViewport(input.url, viewport);
      if (result.hasIssues) {
        issues.push(...result.issues);
      }
    }
    
    return { phase: 'responsiveness', issues };
  }
}
```

### Code Quality Agent

```typescript
class CodeQualityAgent extends BaseAgent {
  async process(input: CodeReviewInput): Promise<AgentResult> {
    const analyses = await Promise.all([
      this.analyzeComplexity(input.code),
      this.detectPatterns(input.code),
      this.checkDuplication(input.code),
      this.analyzeDependencies(input.code)
    ]);
    
    return {
      agent: this.name,
      status: this.calculateStatus(analyses),
      findings: {
        complexity: analyses[0],
        patterns: analyses[1],
        duplication: analyses[2],
        dependencies: analyses[3]
      },
      recommendations: this.generateRecommendations(analyses)
    };
  }
  
  private async analyzeComplexity(code: string): Promise<ComplexityAnalysis> {
    // Use tools like ESLint complexity plugin
    const ast = parseCode(code);
    const functions = extractFunctions(ast);
    
    const complexFunctions = functions.filter(fn => 
      calculateCyclomaticComplexity(fn) > 10
    );
    
    return {
      averageComplexity: calculateAverage(functions),
      highComplexityFunctions: complexFunctions.map(fn => ({
        name: fn.name,
        complexity: calculateCyclomaticComplexity(fn),
        recommendation: 'Consider breaking down into smaller functions'
      }))
    };
  }
  
  private async detectPatterns(code: string): Promise<PatternAnalysis> {
    const antiPatterns = [];
    
    // Detect God objects
    const classes = extractClasses(code);
    for (const cls of classes) {
      if (cls.methods.length > 20) {
        antiPatterns.push({
          type: 'god-object',
          location: cls.name,
          suggestion: 'Break into smaller, focused classes'
        });
      }
    }
    
    // Detect other anti-patterns
    // ...
    
    return { antiPatterns };
  }
}
```

---

## Agent Coordination

### Orchestrator

```typescript
class AgentOrchestrator {
  private agents: Map<string, BaseAgent> = new Map();
  private bus: AgentCommunicationBus;
  
  constructor() {
    this.bus = new AgentCommunicationBus();
  }
  
  registerAgent(agent: BaseAgent): void {
    this.agents.set(agent.name, agent);
  }
  
  async coordinateReview(context: ReviewContext): Promise<ReviewResult> {
    // Determine which agents to invoke
    const relevantAgents = this.selectAgents(context);
    
    // Execute agents in parallel where possible
    const results = await Promise.allSettled(
      relevantAgents.map(agent => 
        agent.process(context)
      )
    );
    
    // Aggregate results
    return this.aggregateResults(results);
  }
  
  private selectAgents(context: ReviewContext): BaseAgent[] {
    const agents = [];
    
    // Always run core agents
    agents.push(
      this.agents.get('code-quality'),
      this.agents.get('security')
    );
    
    // Conditional agents
    if (context.hasUIChanges) {
      agents.push(this.agents.get('design-review'));
    }
    
    if (context.hasAPIChanges) {
      agents.push(this.agents.get('documentation'));
    }
    
    return agents.filter(a => a !== undefined);
  }
  
  private aggregateResults(results: PromiseSettledResult<AgentResult>[]): ReviewResult {
    const findings = [];
    const blockers = [];
    
    for (const result of results) {
      if (result.status === 'fulfilled') {
        findings.push(...result.value.findings);
        
        if (result.value.status === 'blocked') {
          blockers.push({
            agent: result.value.agent,
            reason: result.value.findings[0]
          });
        }
      }
    }
    
    return {
      overallStatus: blockers.length > 0 ? 'blocked' : 'passed',
      findings,
      blockers,
      summary: this.generateSummary(findings)
    };
  }
}
```

### Workflow Automation

```typescript
class WorkflowAutomation {
  private orchestrator: AgentOrchestrator;
  
  async onPullRequest(pr: PullRequest): Promise<void> {
    console.log(`Reviewing PR #${pr.number}`);
    
    // Stage 1: Pre-commit checks
    await this.runPreCommitChecks(pr);
    
    // Stage 2: Code review
    const reviewResult = await this.orchestrator.coordinateReview({
      prNumber: pr.number,
      files: pr.changedFiles,
      hasUIChanges: this.hasUIChanges(pr.changedFiles),
      hasAPIChanges: this.hasAPIChanges(pr.changedFiles)
    });
    
    // Stage 3: Post review comment
    await this.postReviewComment(pr, reviewResult);
    
    // Stage 4: Update PR status
    if (reviewResult.blockers.length > 0) {
      await this.blockPR(pr, reviewResult.blockers);
    } else {
      await this.approvePR(pr);
    }
  }
  
  private async runPreCommitChecks(pr: PullRequest): Promise<void> {
    const checks = [
      this.checkLinting(pr),
      this.checkTests(pr),
      this.checkSecurity(pr)
    ];
    
    await Promise.all(checks);
  }
  
  async onDeploy(deployment: Deployment): Promise<void> {
    // Post-deployment monitoring
    const monitoringAgent = this.orchestrator.agents.get('monitoring');
    
    await monitoringAgent.process({
      type: 'deployment',
      environment: deployment.environment,
      version: deployment.version,
      timestamp: new Date()
    });
  }
}
```

---

## Agent Configuration

### Agent Registry

```yaml
# agent-config.yaml
agents:
  design-review:
    enabled: true
    triggers:
      - pull_request
      - file_changes: ['*.tsx', '*.jsx', '*.css', '*.scss']
    config:
      viewports: [375, 768, 1440]
      check_accessibility: true
      check_performance: true
    priority: critical
    
  code-quality:
    enabled: true
    triggers:
      - pull_request
    config:
      max_complexity: 10
      max_duplicat ion: 3
      check_patterns: true
    priority: high
    
  security:
    enabled: true
    triggers:
      - pull_request
      - dependency_update
    config:
      scan_dependencies: true
      check_secrets: true
      check_vulnerabilities: true
    priority: critical
    
  testing:
    enabled: true
    triggers:
      - new_feature
      - coverage_below: 85
    config:
      generate_unit_tests: true
      generate_integration_tests: false
    priority: medium
    
orchestration:
  parallel_execution: true
  timeout: 300  # seconds
  retry_on_failure: true
  max_retries: 3
```

---

**Version**: 2.0.0  
**Last Updated**: 2025-01-07  
**Related Docs**: CLAUDE_CORE.md, CLAUDE_DEVOPS.md

