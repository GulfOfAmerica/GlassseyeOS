# Intelligence Engine Documentation

## Overview

The Intelligence Engine is the ML-powered learning and adaptation system for Glasseye AI OS. It enables the system to learn from bug bounty findings, improve detection capabilities, and optimize attack strategies over time.

## Architecture

### Components

```
intelligence_engine/
├── engine.py              # Main intelligence engine
├── pattern_recognizer.py  # Vulnerability pattern detection
├── knowledge_base.py      # SQLite storage for findings
└── models.py             # ML models for prediction
```

### Data Flow

```
Finding Discovery → Pattern Extraction → Classification → Severity Prediction
                                                           ↓
Bug Bounty Submission ← Attack Vector Selection ← Target Priority Ranking
                                                           ↓
Feedback Collection → Model Update → Knowledge Base Update
```

## Core Classes

### IntelligenceEngine

Main orchestrator for intelligence operations.

**Key Methods:**

- `analyze_vulnerability(finding: Finding) -> Analysis`
  - Analyzes a vulnerability using pattern recognition and ML models
  - Returns comprehensive analysis with classification, severity, and recommendations
  
- `learn_from_submission(submission: BugBountyReport) -> None`
  - Learns from successful or failed bug bounty submissions
  - Updates models and knowledge base

- `predict_vulnerability(target: Target) -> Prediction`
  - Predicts likely vulnerabilities for a target
  - Returns vulnerability type, confidence, and success probability

- `recommend_attack_vectors(target: Target) -> List[AttackVector]`
  - Recommends optimal attack vectors based on historical success
  - Ranks by success rate and effort required

- `update_models(feedback: Feedback) -> None`
  - Updates ML models based on operational feedback
  - Triggers retraining when sufficient data available

- `get_success_metrics(days: int = 30) -> Metrics`
  - Returns performance metrics for specified time period
  - Includes accuracy, success rate, and bounty totals

**Configuration:**

```python
engine = IntelligenceEngine(
    data_dir=Path("/data/knowledge-base"),
    enable_training=True,      # Enable ML model training
    auto_update=True,          # Auto-update models periodically
    update_interval=3600,      # Update every hour
)

await engine.start()
```

### PatternRecognizer

Extracts and matches vulnerability patterns in code.

**Pattern Types:**

- `CODE_SIGNATURE` - Code-level patterns (dangerous functions, hardcoded secrets)
- `API_BEHAVIOR` - API endpoint patterns (missing auth, rate limiting)
- `DATA_FLOW` - Data flow patterns (taint analysis)
- `AUTHENTICATION` - Auth/authz patterns
- `INPUT_VALIDATION` - Input validation issues
- `CRYPTOGRAPHIC` - Cryptographic weaknesses
- `CONTRACT_BYTECODE` - Smart contract patterns
- `NETWORK_TRAFFIC` - Network behavior patterns

**Usage:**

```python
recognizer = PatternRecognizer()

# Extract patterns from code
patterns = recognizer.extract_patterns(source_code, context="api.py")

# Match against known vulnerabilities
matches = recognizer.match_vulnerabilities(patterns)

# Score confidence
for match in matches:
    confidence = recognizer.score_confidence(match)
    print(f"{match.pattern_id}: {confidence:.2%}")
```

**Built-in Patterns:**

- IDOR detection (sequential IDs, direct references)
- SQL injection (string concatenation, unsafe queries)
- XSS (unescaped output, innerHTML assignment)
- Authentication bypass (commented checks, weak comparisons)
- Smart contract vulnerabilities (reentrancy, integer overflow)
- Access control issues (missing modifiers)
- Cryptographic weaknesses (weak algorithms)

### KnowledgeBase

SQLite-based storage for vulnerability findings and exploit data.

**Schema:**

```sql
-- Findings table
findings (
    id, title, description, vulnerability_type, severity,
    target_id, target_name, target_type, code, url,
    proof_of_concept, impact, remediation, status,
    validated, bounty_amount, cve_id, cwe_id,
    discovered_at, submission_date, tags, metadata
)

-- Exploit chains table
exploit_chains (
    id, name, description, steps, vulnerability_types,
    target_types, success_rate, difficulty, metadata
)

-- CVE/CWE mapping
cve_cwe_mapping (
    cve_id, cwe_id, description, severity, cvss_score,
    exploit_available, metadata
)

-- Attack vectors
attack_vectors (
    id, name, type, target_type, vulnerability_type,
    success_count, total_attempts, avg_bounty,
    templates, prerequisites, metadata
)

-- Pattern signatures
pattern_signatures (
    id, pattern_type, signature, description,
    vulnerability_type, severity, confidence,
    match_count, success_count, regex_pattern,
    keywords, metadata
)
```

**Usage:**

```python
kb = KnowledgeBase("/data/vulnerabilities.db")
await kb.initialize()

# Store finding
finding = Finding(
    id="finding-001",
    title="IDOR in user profile",
    description="Users can access other profiles",
    vulnerability_type="idor",
    severity=7.5,
)
await kb.store_finding(finding)

# Query similar findings
similar = await kb.query_similar(finding, limit=5)

# Get statistics
stats = await kb.get_statistics()
```

## ML Models

### 1. VulnerabilityClassifier

**Purpose:** Classify vulnerability types from code and metadata

**Algorithm:** Random Forest with TF-IDF text features

**Input Features:**
- Title text
- Description text
- Code snippets
- Metadata

**Output:** Vulnerability type (IDOR, XSS, SQLi, Reentrancy, etc.)

**Training:**

```python
classifier = VulnerabilityClassifier(model_dir)

# Train on validated findings
validated_findings = [f for f in findings if f.validated]
await classifier.train(validated_findings)

# Predict
vuln_types = await classifier.predict(new_finding)
```

**Performance:** 75-85% accuracy with 100+ training samples

### 2. SeverityPredictor

**Purpose:** Predict severity scores (0-10 scale)

**Algorithm:** Gradient Boosting Regressor

**Input Features:**
- Description length
- Code length
- Has proof of concept
- Has impact statement
- Vulnerability type hash
- Target type hash

**Output:** Severity score (0.0 - 10.0)

**Training:**

```python
predictor = SeverityPredictor(model_dir)
await predictor.train(findings)

# Predict severity
severity = await predictor.predict(finding)
# Returns: 7.5
```

**Fallback Heuristics:**
- RCE: 9.5
- SQL Injection / Reentrancy: 8.5
- IDOR / Auth bypass: 7.5
- XSS / CSRF: 6.5
- Default: 5.0

### 3. TargetPriorityRanker

**Purpose:** Rank target priority for research efforts

**Algorithm:** Gradient Boosting Regressor

**Input Features:**
- Historical success rate
- Average bounty
- Average severity
- Total findings
- Successful findings

**Output:** Priority score (0-100)

**Training:**

```python
ranker = TargetPriorityRanker(model_dir)
await ranker.train(findings)

# Rank target
priority = await ranker.predict(target)
# Returns: 85.0 (high priority)
```

**Priority Calculation:**
```
priority = (success_rate * 40) + (avg_bounty / 100, max 30) + (avg_severity * 3)
```

### 4. ExploitSuccessEstimator

**Purpose:** Estimate probability of successful exploitation

**Algorithm:** Logistic Regression

**Input Features:**
- Severity
- Description completeness
- Has proof of concept
- Has code sample
- Vulnerability type

**Output:** Success probability (0.0 - 1.0)

**Training:**

```python
estimator = ExploitSuccessEstimator(model_dir)
await estimator.train(findings)

# Estimate success
probability = await estimator.predict(
    target_features,
    vuln_type,
    attack_vectors
)
# Returns: 0.73 (73% probability)
```

## Training Data Requirements

### Minimum Requirements

- **VulnerabilityClassifier:** 10+ validated findings per class
- **SeverityPredictor:** 5+ validated findings with severity scores
- **TargetPriorityRanker:** 5+ targets with multiple findings
- **ExploitSuccessEstimator:** 5+ findings with success/failure data

### Optimal Requirements

- **VulnerabilityClassifier:** 100+ validated findings per class
- **SeverityPredictor:** 50+ validated findings
- **TargetPriorityRanker:** 20+ targets with 5+ findings each
- **ExploitSuccessEstimator:** 100+ findings with outcomes

### Data Collection

```python
# Collect from successful submissions
submission = BugBountyReport(
    id="sub-001",
    target_id="target-001",
    finding_id="finding-001",
    vulnerability_type=VulnerabilityType.IDOR,
    severity="high",
    bounty_awarded=1500,
    time_to_discovery=3600,
    time_to_report=1800,
    accepted=True,
    feedback="Critical impact, well documented",
    submission_date=datetime.utcnow(),
)

await engine.learn_from_submission(submission)
```

## Integration

### With Orchestrator

```python
from glasseye_os.core.system import GlasseyeOS
from glasseye_os.core.intelligence import IntelligenceEngine

# In GlasseyeOS system initialization
class GlasseyeOS:
    def __init__(self):
        # ... existing init ...
        
        self.intelligence_engine = IntelligenceEngine(
            data_dir=self.config.base_dir / "data" / "knowledge-base",
            enable_training=True,
            auto_update=True,
        )
    
    async def start(self):
        await self.intelligence_engine.start()
        # ... rest of startup ...
```

### With Agents

```python
# In security scanner agent
async def scan_target(target: Target):
    # Get prediction from intelligence engine
    prediction = await intelligence_engine.predict_vulnerability(target)
    
    # Use recommended attack vectors
    for vector in prediction.recommended_vectors:
        result = await execute_attack(vector)
        
        # Provide feedback
        feedback = Feedback(
            source="security_scanner",
            finding_id=result.finding_id,
            success=result.success,
            metrics={"attempts": result.attempts, "time": result.time},
            timestamp=datetime.utcnow(),
        )
        await intelligence_engine.update_models(feedback)
```

## API Reference

### Data Classes

```python
@dataclass
class Finding:
    id: str
    title: str
    description: str
    vulnerability_type: Optional[str]
    severity: Optional[float]
    target_id: Optional[str]
    code: Optional[str]
    validated: bool
    bounty_amount: Optional[int]
    # ... more fields

@dataclass
class Target:
    id: str
    name: str
    type: TargetType
    platform: Optional[str]
    technologies: List[str]
    scope: List[str]
    bounty_range: Tuple[int, int]

@dataclass
class Analysis:
    finding_id: str
    vulnerability_types: List[VulnerabilityType]
    confidence_scores: Dict[str, float]
    severity_score: float
    patterns_matched: List[Pattern]
    similar_findings: List[Finding]
    exploit_chains: List[List[str]]
    recommendations: List[str]

@dataclass
class Prediction:
    target_id: str
    vulnerability_type: VulnerabilityType
    confidence: float
    severity_estimate: float
    success_probability: float
    recommended_vectors: List[AttackVector]
    reasoning: str

@dataclass
class AttackVector:
    name: str
    type: str
    priority: int
    success_rate: float
    effort_estimate: int
    payload_templates: List[str]
    prerequisites: List[str]

@dataclass
class Metrics:
    total_findings: int
    successful_submissions: int
    total_bounty_earned: int
    average_severity: float
    prediction_accuracy: float
    pattern_match_rate: float
    model_performance: Dict[str, float]
    top_vulnerability_types: List[Tuple[str, int]]
```

### Enumerations

```python
class VulnerabilityType(Enum):
    IDOR = "idor"
    XSS = "xss"
    SQLI = "sql_injection"
    REENTRANCY = "reentrancy"
    ACCESS_CONTROL = "access_control"
    CSRF = "csrf"
    SSRF = "ssrf"
    RCE = "remote_code_execution"
    AUTHENTICATION_BYPASS = "auth_bypass"
    INTEGER_OVERFLOW = "integer_overflow"
    UNKNOWN = "unknown"

class TargetType(Enum):
    WEB_APP = "web_application"
    API = "api"
    SMART_CONTRACT = "smart_contract"
    MOBILE_APP = "mobile"
    NETWORK = "network"
```

## Metrics and Monitoring

### Success Metrics

```python
metrics = await engine.get_success_metrics(days=30)

print(f"Total findings: {metrics.total_findings}")
print(f"Successful: {metrics.successful_submissions}")
print(f"Bounty earned: ${metrics.total_bounty_earned}")
print(f"Prediction accuracy: {metrics.prediction_accuracy:.2%}")
print(f"Pattern match rate: {metrics.pattern_match_rate:.2%}")

# Model performance
for model, accuracy in metrics.model_performance.items():
    print(f"{model}: {accuracy:.2%}")

# Top vulnerabilities
for vuln_type, count in metrics.top_vulnerability_types:
    print(f"{vuln_type}: {count} findings")
```

### Continuous Improvement

The engine automatically:
- Updates models every hour (configurable)
- Retrains when 10+ new validated findings available
- Adjusts pattern confidences based on match success
- Updates attack vector success rates
- Tracks model accuracy over time

## Performance Optimization

### Model Loading

Models are loaded asynchronously on startup:

```python
await engine.start()  # Loads all 4 models in parallel
```

### Caching

Pattern signatures and attack vectors are cached in SQLite with indices for fast lookup.

### Batch Processing

Process multiple findings efficiently:

```python
findings = await kb.get_all_findings()

# Batch analyze
analyses = await asyncio.gather(*[
    engine.analyze_vulnerability(f) for f in findings
])
```

## Troubleshooting

### Models Not Training

**Symptom:** Models remain at fallback accuracy

**Solutions:**
- Check if `enable_training=True`
- Verify sufficient training data (10+ validated findings)
- Check logs for training errors
- Ensure scikit-learn is installed

### Low Prediction Accuracy

**Symptom:** Prediction accuracy < 50%

**Solutions:**
- Increase training data quantity
- Improve training data quality (validate findings manually)
- Check for class imbalance
- Retrain models with better features

### Pattern Match Rate Low

**Symptom:** Few patterns matched

**Solutions:**
- Add custom patterns for your domain
- Adjust pattern confidence thresholds
- Improve code normalization
- Check pattern regex correctness

## Examples

### Complete Workflow

```python
# Initialize
engine = IntelligenceEngine(data_dir="/data/kb")
await engine.start()

# Analyze new finding
finding = Finding(
    id="new-001",
    title="IDOR in API",
    description="User can access other user data",
    code="user = db.get(request.params['id'])",
)

analysis = await engine.analyze_vulnerability(finding)
print(f"Types: {analysis.vulnerability_types}")
print(f"Severity: {analysis.severity_score}")
print(f"Recommendations: {analysis.recommendations}")

# Submit for bounty
submission = BugBountyReport(
    id="sub-001",
    target_id="target-001",
    finding_id="new-001",
    vulnerability_type=VulnerabilityType.IDOR,
    severity="high",
    bounty_awarded=1000,
    accepted=True,
    feedback="Good find",
    submission_date=datetime.utcnow(),
    # ... more fields
)

# Learn from outcome
await engine.learn_from_submission(submission)

# Predict for new target
target = Target(
    id="target-002",
    name="new-app.com",
    type=TargetType.API,
    bounty_range=(500, 5000),
)

prediction = await engine.predict_vulnerability(target)
print(f"Predicted: {prediction.vulnerability_type}")
print(f"Confidence: {prediction.confidence:.2%}")
print(f"Success probability: {prediction.success_probability:.2%}")

for vector in prediction.recommended_vectors[:3]:
    print(f"- {vector.name}: {vector.success_rate:.2%} success rate")
```

## Future Enhancements

- Deep learning models for code analysis
- Graph neural networks for exploit chain prediction
- Reinforcement learning for attack strategy optimization
- Active learning for data collection
- Federated learning across multiple Glasseye instances
- Transformer models for natural language analysis
- Time series analysis for trend prediction

## References

- CVSS v3.1 Specification
- CWE Top 25
- OWASP Top 10
- Smart Contract Weakness Classification (SWC)
- Bug Bounty Methodologies
