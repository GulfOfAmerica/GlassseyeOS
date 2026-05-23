"""Main Intelligence Engine for Glasseye OS

This module implements the ML-powered intelligence engine that learns from bug bounty
findings and improves detection capabilities over time.
"""

import asyncio
import json
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict, field
from datetime import datetime, timedelta
from pathlib import Path
from enum import Enum

from glasseye_os.core.intelligence.pattern_recognizer import PatternRecognizer, Pattern, Match
from glasseye_os.core.intelligence.knowledge_base import KnowledgeBase, Finding
from glasseye_os.core.intelligence.models import (
    VulnerabilityClassifier,
    SeverityPredictor,
    TargetPriorityRanker,
    ExploitSuccessEstimator,
)

logger = logging.getLogger(__name__)


class VulnerabilityType(str, Enum):
    """Vulnerability classification types"""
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
    ORACLE_MANIPULATION = "oracle_manipulation"
    FLASH_LOAN_ATTACK = "flash_loan"
    UNKNOWN = "unknown"


class TargetType(str, Enum):
    """Target platform types"""
    WEB_APP = "web_application"
    API = "api"
    SMART_CONTRACT = "smart_contract"
    MOBILE_APP = "mobile"
    NETWORK = "network"
    CLOUD = "cloud"


@dataclass
class Target:
    """Represents a bug bounty target"""
    id: str
    name: str
    type: TargetType
    url: Optional[str] = None
    platform: Optional[str] = None
    technologies: List[str] = field(default_factory=list)
    scope: List[str] = field(default_factory=list)
    out_of_scope: List[str] = field(default_factory=list)
    bounty_range: Tuple[int, int] = (0, 0)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Analysis:
    """Vulnerability analysis result"""
    finding_id: str
    vulnerability_types: List[VulnerabilityType]
    confidence_scores: Dict[str, float]
    severity_score: float
    cvss_score: float
    patterns_matched: List[Pattern]
    similar_findings: List[Finding]
    exploit_chains: List[List[str]]
    recommendations: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Prediction:
    """Vulnerability prediction"""
    target_id: str
    vulnerability_type: VulnerabilityType
    confidence: float
    severity_estimate: float
    success_probability: float
    recommended_vectors: List['AttackVector']
    reasoning: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AttackVector:
    """Attack vector recommendation"""
    name: str
    type: str
    priority: int
    success_rate: float
    effort_estimate: int
    payload_templates: List[str]
    prerequisites: List[str]
    detection_likelihood: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BugBountyReport:
    """Bug bounty submission report"""
    id: str
    target_id: str
    finding_id: str
    vulnerability_type: VulnerabilityType
    severity: str
    bounty_awarded: int
    time_to_discovery: int
    time_to_report: int
    accepted: bool
    feedback: str
    submission_date: datetime
    resolution_date: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Feedback:
    """Feedback from security operations"""
    source: str
    finding_id: str
    success: bool
    metrics: Dict[str, Any]
    timestamp: datetime
    notes: str = ""


@dataclass
class Metrics:
    """Intelligence engine performance metrics"""
    total_findings: int
    successful_submissions: int
    total_bounty_earned: int
    average_severity: float
    prediction_accuracy: float
    pattern_match_rate: float
    model_performance: Dict[str, float]
    top_vulnerability_types: List[Tuple[str, int]]
    time_range_days: int
    last_updated: datetime


class IntelligenceEngine:
    """
    ML-powered intelligence engine for bug bounty research.
    
    Capabilities:
    - Learn from successful and failed bug bounty submissions
    - Extract and recognize vulnerability patterns
    - Predict vulnerability likelihood in targets
    - Recommend optimal attack vectors
    - Continuously improve detection models
    """
    
    def __init__(
        self,
        data_dir: Path,
        enable_training: bool = True,
        auto_update: bool = True,
        update_interval: int = 3600,
    ):
        self.data_dir = Path(data_dir)
        self.enable_training = enable_training
        self.auto_update = auto_update
        self.update_interval = update_interval
        
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "models").mkdir(exist_ok=True)
        (self.data_dir / "patterns").mkdir(exist_ok=True)
        (self.data_dir / "metrics").mkdir(exist_ok=True)
        
        db_path = self.data_dir / "knowledge-base" / "vulnerabilities.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.knowledge_base = KnowledgeBase(str(db_path))
        self.pattern_recognizer = PatternRecognizer()
        
        model_dir = self.data_dir / "models"
        self.vulnerability_classifier = VulnerabilityClassifier(model_dir)
        self.severity_predictor = SeverityPredictor(model_dir)
        self.priority_ranker = TargetPriorityRanker(model_dir)
        self.success_estimator = ExploitSuccessEstimator(model_dir)
        
        self._running = False
        self._update_task: Optional[asyncio.Task] = None
        
        logger.info(f"Intelligence engine initialized at {data_dir}")
    
    async def start(self) -> None:
        """Start the intelligence engine"""
        if self._running:
            logger.warning("Intelligence engine already running")
            return
        
        self._running = True
        
        await self.knowledge_base.initialize()
        await self._load_models()
        
        if self.auto_update:
            self._update_task = asyncio.create_task(self._auto_update_loop())
        
        logger.info("Intelligence engine started")
    
    async def stop(self) -> None:
        """Stop the intelligence engine"""
        self._running = False
        
        if self._update_task:
            self._update_task.cancel()
            try:
                await self._update_task
            except asyncio.CancelledError:
                pass
        
        await self.knowledge_base.close()
        logger.info("Intelligence engine stopped")
    
    async def analyze_vulnerability(self, finding: Finding) -> Analysis:
        """
        Analyze a vulnerability finding using ML models and pattern recognition.
        
        Args:
            finding: The vulnerability finding to analyze
            
        Returns:
            Comprehensive analysis with classification, severity, and recommendations
        """
        logger.info(f"Analyzing finding: {finding.id}")
        
        patterns = self.pattern_recognizer.extract_patterns(finding.code or "")
        matches = self.pattern_recognizer.match_vulnerabilities(patterns)
        
        vuln_types = await self.vulnerability_classifier.predict(finding)
        severity_score = await self.severity_predictor.predict(finding)
        
        similar = await self.knowledge_base.query_similar(finding, limit=5)
        
        exploit_chains = self._reconstruct_exploit_chains(matches, similar)
        recommendations = self._generate_recommendations(vuln_types, severity_score, matches)
        
        confidence_scores = {
            vtype.value: self.pattern_recognizer.score_confidence(match)
            for vtype, match in zip(vuln_types, matches[:len(vuln_types)])
        }
        
        analysis = Analysis(
            finding_id=finding.id,
            vulnerability_types=vuln_types,
            confidence_scores=confidence_scores,
            severity_score=severity_score,
            cvss_score=self._calculate_cvss(severity_score),
            patterns_matched=patterns,
            similar_findings=similar,
            exploit_chains=exploit_chains,
            recommendations=recommendations,
        )
        
        logger.info(
            f"Analysis complete: {len(vuln_types)} types, "
            f"severity {severity_score:.2f}, "
            f"{len(patterns)} patterns"
        )
        
        return analysis
    
    async def learn_from_submission(self, submission: BugBountyReport) -> None:
        """
        Learn from a bug bounty submission (successful or failed).
        
        Updates models and knowledge base based on submission outcome.
        
        Args:
            submission: The bug bounty report with outcome data
        """
        logger.info(f"Learning from submission: {submission.id}")
        
        finding = await self.knowledge_base.get_finding(submission.finding_id)
        if not finding:
            logger.warning(f"Finding {submission.finding_id} not found")
            return
        
        finding.validated = submission.accepted
        finding.bounty_amount = submission.bounty_awarded
        finding.submission_date = submission.submission_date
        finding.metadata["feedback"] = submission.feedback
        finding.metadata["time_to_discovery"] = submission.time_to_discovery
        finding.metadata["time_to_report"] = submission.time_to_report
        
        await self.knowledge_base.update_finding(finding)
        
        if self.enable_training:
            await self._update_models_from_submission(submission, finding)
        
        await self._update_success_metrics(submission)
        
        logger.info(
            f"Learned from submission: accepted={submission.accepted}, "
            f"bounty=${submission.bounty_awarded}"
        )
    
    async def predict_vulnerability(self, target: Target) -> Prediction:
        """
        Predict vulnerability likelihood for a target.
        
        Args:
            target: The target to assess
            
        Returns:
            Prediction with vulnerability type, confidence, and recommendations
        """
        logger.info(f"Predicting vulnerabilities for target: {target.name}")
        
        target_features = self._extract_target_features(target)
        
        vuln_type = await self.vulnerability_classifier.predict_from_target(target_features)
        severity = await self.severity_predictor.predict_from_target(target_features)
        priority = await self.priority_ranker.predict(target)
        
        attack_vectors = await self.recommend_attack_vectors(target)
        
        success_prob = await self.success_estimator.predict(
            target_features,
            vuln_type,
            attack_vectors
        )
        
        reasoning = self._generate_prediction_reasoning(
            target, vuln_type, severity, priority, attack_vectors
        )
        
        prediction = Prediction(
            target_id=target.id,
            vulnerability_type=vuln_type,
            confidence=priority / 100.0,
            severity_estimate=severity,
            success_probability=success_prob,
            recommended_vectors=attack_vectors,
            reasoning=reasoning,
        )
        
        logger.info(
            f"Prediction: {vuln_type.value}, "
            f"confidence {prediction.confidence:.2f}, "
            f"success probability {success_prob:.2f}"
        )
        
        return prediction
    
    async def recommend_attack_vectors(self, target: Target) -> List[AttackVector]:
        """
        Recommend optimal attack vectors for a target.
        
        Args:
            target: The target to generate recommendations for
            
        Returns:
            Ranked list of attack vectors with success rates and templates
        """
        logger.debug(f"Generating attack vector recommendations for {target.name}")
        
        historical_vectors = await self._get_successful_vectors(target.type)
        
        ranked_vectors = []
        for vector_data in historical_vectors:
            success_rate = await self._calculate_vector_success_rate(
                vector_data, target
            )
            
            vector = AttackVector(
                name=vector_data["name"],
                type=vector_data["type"],
                priority=vector_data.get("priority", 50),
                success_rate=success_rate,
                effort_estimate=vector_data.get("effort_estimate", 5),
                payload_templates=vector_data.get("templates", []),
                prerequisites=vector_data.get("prerequisites", []),
                detection_likelihood=vector_data.get("detection_likelihood", 0.5),
            )
            ranked_vectors.append(vector)
        
        ranked_vectors.sort(
            key=lambda v: (v.success_rate, -v.effort_estimate),
            reverse=True
        )
        
        logger.debug(f"Generated {len(ranked_vectors)} attack vector recommendations")
        return ranked_vectors[:10]
    
    async def update_models(self, feedback: Feedback) -> None:
        """
        Update ML models based on feedback.
        
        Args:
            feedback: Feedback from security operations
        """
        logger.info(f"Processing feedback from {feedback.source}")
        
        finding = await self.knowledge_base.get_finding(feedback.finding_id)
        if not finding:
            logger.warning(f"Finding {feedback.finding_id} not found")
            return
        
        finding.metadata["feedback"] = {
            "source": feedback.source,
            "success": feedback.success,
            "metrics": feedback.metrics,
            "timestamp": feedback.timestamp.isoformat(),
            "notes": feedback.notes,
        }
        
        await self.knowledge_base.update_finding(finding)
        
        if self.enable_training and feedback.success:
            await self._retrain_models()
        
        logger.info(f"Models updated from feedback: success={feedback.success}")
    
    async def get_success_metrics(self, days: int = 30) -> Metrics:
        """
        Get intelligence engine performance metrics.
        
        Args:
            days: Number of days to include in metrics
            
        Returns:
            Comprehensive performance metrics
        """
        logger.debug(f"Calculating metrics for last {days} days")
        
        since = datetime.utcnow() - timedelta(days=days)
        findings = await self.knowledge_base.get_findings_since(since)
        
        total = len(findings)
        successful = sum(1 for f in findings if f.validated)
        total_bounty = sum(f.bounty_amount or 0 for f in findings)
        avg_severity = sum(f.severity or 0 for f in findings) / max(total, 1)
        
        vuln_counts: Dict[str, int] = {}
        for f in findings:
            vtype = f.vulnerability_type or "unknown"
            vuln_counts[vtype] = vuln_counts.get(vtype, 0) + 1
        
        top_types = sorted(vuln_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        prediction_accuracy = await self._calculate_prediction_accuracy(findings)
        pattern_match_rate = await self._calculate_pattern_match_rate(findings)
        
        model_performance = {
            "classifier": await self.vulnerability_classifier.get_accuracy(),
            "severity_predictor": await self.severity_predictor.get_accuracy(),
            "priority_ranker": await self.priority_ranker.get_accuracy(),
            "success_estimator": await self.success_estimator.get_accuracy(),
        }
        
        metrics = Metrics(
            total_findings=total,
            successful_submissions=successful,
            total_bounty_earned=total_bounty,
            average_severity=avg_severity,
            prediction_accuracy=prediction_accuracy,
            pattern_match_rate=pattern_match_rate,
            model_performance=model_performance,
            top_vulnerability_types=top_types,
            time_range_days=days,
            last_updated=datetime.utcnow(),
        )
        
        await self._save_metrics(metrics)
        
        logger.info(
            f"Metrics: {total} findings, {successful} successful, "
            f"${total_bounty} earned, {prediction_accuracy:.2%} accuracy"
        )
        
        return metrics
    
    async def _load_models(self) -> None:
        """Load trained ML models"""
        logger.debug("Loading ML models")
        
        await asyncio.gather(
            self.vulnerability_classifier.load(),
            self.severity_predictor.load(),
            self.priority_ranker.load(),
            self.success_estimator.load(),
        )
        
        logger.info("ML models loaded")
    
    async def _auto_update_loop(self) -> None:
        """Auto-update loop for continuous learning"""
        while self._running:
            try:
                await asyncio.sleep(self.update_interval)
                
                if self.enable_training:
                    logger.info("Starting auto-update cycle")
                    await self._retrain_models()
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Auto-update error: {e}", exc_info=True)
    
    async def _retrain_models(self) -> None:
        """Retrain all ML models with latest data"""
        logger.info("Retraining ML models")
        
        findings = await self.knowledge_base.get_all_findings()
        validated_findings = [f for f in findings if f.validated]
        
        if len(validated_findings) < 10:
            logger.warning(f"Insufficient training data: {len(validated_findings)} findings")
            return
        
        await asyncio.gather(
            self.vulnerability_classifier.train(validated_findings),
            self.severity_predictor.train(validated_findings),
            self.priority_ranker.train(validated_findings),
            self.success_estimator.train(validated_findings),
        )
        
        logger.info(f"Models retrained on {len(validated_findings)} validated findings")
    
    async def _update_models_from_submission(
        self,
        submission: BugBountyReport,
        finding: Finding
    ) -> None:
        """Update models based on submission outcome"""
        if submission.accepted:
            await self.vulnerability_classifier.update([finding])
            await self.severity_predictor.update([finding])
    
    async def _update_success_metrics(self, submission: BugBountyReport) -> None:
        """Update success metrics based on submission"""
        metrics_file = self.data_dir / "metrics" / "submissions.json"
        
        try:
            if metrics_file.exists():
                with open(metrics_file) as f:
                    data = json.load(f)
            else:
                data = {"submissions": []}
            
            data["submissions"].append(asdict(submission))
            
            with open(metrics_file, "w") as f:
                json.dump(data, f, indent=2, default=str)
                
        except Exception as e:
            logger.error(f"Failed to update metrics: {e}")
    
    def _extract_target_features(self, target: Target) -> Dict[str, Any]:
        """Extract features from target for ML models"""
        return {
            "type": target.type.value,
            "platform": target.platform or "unknown",
            "technologies": target.technologies,
            "scope_size": len(target.scope),
            "bounty_max": target.bounty_range[1],
        }
    
    async def _get_successful_vectors(self, target_type: TargetType) -> List[Dict[str, Any]]:
        """Get historically successful attack vectors for target type"""
        findings = await self.knowledge_base.get_findings_by_type(target_type)
        successful = [f for f in findings if f.validated and f.bounty_amount and f.bounty_amount > 0]
        
        vectors: Dict[str, Dict[str, Any]] = {}
        for finding in successful:
            attack_vector = finding.metadata.get("attack_vector")
            if attack_vector:
                name = attack_vector.get("name", "unknown")
                if name not in vectors:
                    vectors[name] = {
                        "name": name,
                        "type": attack_vector.get("type", "unknown"),
                        "success_count": 0,
                        "total_bounty": 0,
                        "templates": attack_vector.get("templates", []),
                        "prerequisites": attack_vector.get("prerequisites", []),
                    }
                vectors[name]["success_count"] += 1
                vectors[name]["total_bounty"] += finding.bounty_amount or 0
        
        result = list(vectors.values())
        result.sort(key=lambda x: (x["success_count"], x["total_bounty"]), reverse=True)
        return result
    
    async def _calculate_vector_success_rate(
        self,
        vector_data: Dict[str, Any],
        target: Target
    ) -> float:
        """Calculate success rate for an attack vector on a target"""
        success_count = vector_data.get("success_count", 0)
        total_attempts = max(success_count, 1)
        
        base_rate = success_count / total_attempts
        
        technology_bonus = 0.1 if any(
            tech in target.technologies
            for tech in vector_data.get("compatible_tech", [])
        ) else 0.0
        
        return min(base_rate + technology_bonus, 1.0)
    
    def _reconstruct_exploit_chains(
        self,
        matches: List[Match],
        similar: List[Finding]
    ) -> List[List[str]]:
        """Reconstruct exploit chains from patterns and similar findings"""
        chains = []
        
        for match in matches[:3]:
            chain = [match.pattern_id]
            chain.extend(match.metadata.get("chain_steps", []))
            chains.append(chain)
        
        for finding in similar[:2]:
            chain_data = finding.metadata.get("exploit_chain", [])
            if chain_data:
                chains.append(chain_data)
        
        return chains[:5]
    
    def _generate_recommendations(
        self,
        vuln_types: List[VulnerabilityType],
        severity: float,
        matches: List[Match]
    ) -> List[str]:
        """Generate remediation recommendations"""
        recommendations = []
        
        for vtype in vuln_types[:3]:
            if vtype == VulnerabilityType.IDOR:
                recommendations.append("Implement proper authorization checks")
                recommendations.append("Use indirect object references")
            elif vtype == VulnerabilityType.REENTRANCY:
                recommendations.append("Use checks-effects-interactions pattern")
                recommendations.append("Implement reentrancy guards")
            elif vtype == VulnerabilityType.XSS:
                recommendations.append("Sanitize user input")
                recommendations.append("Use Content Security Policy")
        
        if severity > 7.0:
            recommendations.insert(0, "CRITICAL: Immediate remediation required")
        
        return recommendations[:5]
    
    def _generate_prediction_reasoning(
        self,
        target: Target,
        vuln_type: VulnerabilityType,
        severity: float,
        priority: float,
        vectors: List[AttackVector]
    ) -> str:
        """Generate human-readable reasoning for prediction"""
        reasoning = f"Target '{target.name}' ({target.type.value}) analysis:\n"
        reasoning += f"- Primary vulnerability: {vuln_type.value}\n"
        reasoning += f"- Estimated severity: {severity:.1f}/10\n"
        reasoning += f"- Priority score: {priority:.0f}/100\n"
        
        if vectors:
            reasoning += f"- Recommended attack: {vectors[0].name} "
            reasoning += f"({vectors[0].success_rate:.0%} success rate)\n"
        
        reasoning += f"- Platform: {target.platform or 'unknown'}\n"
        reasoning += f"- Technologies: {', '.join(target.technologies[:3]) or 'unknown'}"
        
        return reasoning
    
    def _calculate_cvss(self, severity: float) -> float:
        """Calculate CVSS score from severity"""
        return min(severity, 10.0)
    
    async def _calculate_prediction_accuracy(self, findings: List[Finding]) -> float:
        """Calculate prediction accuracy from findings"""
        if not findings:
            return 0.0
        
        correct = sum(
            1 for f in findings
            if f.validated and f.metadata.get("predicted_correctly", False)
        )
        return correct / len(findings)
    
    async def _calculate_pattern_match_rate(self, findings: List[Finding]) -> float:
        """Calculate pattern match rate from findings"""
        if not findings:
            return 0.0
        
        matched = sum(
            1 for f in findings
            if f.metadata.get("patterns_matched", 0) > 0
        )
        return matched / len(findings)
    
    async def _save_metrics(self, metrics: Metrics) -> None:
        """Save metrics to file"""
        metrics_file = self.data_dir / "metrics" / "engine_metrics.json"
        
        try:
            with open(metrics_file, "w") as f:
                json.dump(asdict(metrics), f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save metrics: {e}")
