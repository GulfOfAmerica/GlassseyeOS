"""
Quick Start Example for Intelligence Engine

This example demonstrates how to use the intelligence engine for bug bounty research.
"""

import asyncio
from pathlib import Path
from datetime import datetime

from glasseye_os.core.intelligence import (
    IntelligenceEngine,
    VulnerabilityType,
    TargetType,
)
from glasseye_os.core.intelligence.knowledge_base import Finding, FindingStatus
from glasseye_os.core.intelligence.engine import (
    Target,
    BugBountyReport,
    Feedback,
)


async def main():
    """Demonstrate intelligence engine capabilities"""
    
    # Initialize the intelligence engine
    print("🧠 Initializing Intelligence Engine...")
    engine = IntelligenceEngine(
        data_dir=Path("./data/knowledge-base"),
        enable_training=True,
        auto_update=False,  # Manual updates for demo
    )
    
    await engine.start()
    print("✅ Intelligence engine started\n")
    
    # Example 1: Analyze a vulnerability finding
    print("=" * 60)
    print("Example 1: Analyze Vulnerability Finding")
    print("=" * 60)
    
    finding = Finding(
        id="demo-001",
        title="IDOR in User Profile API",
        description="""
        The /api/users/{user_id} endpoint allows any authenticated user to 
        access other users' profile data by simply changing the user_id parameter.
        No authorization check is performed to verify ownership.
        """,
        code="""
        @app.get("/api/users/{user_id}")
        async def get_user(user_id: int):
            user = db.query(User).filter(User.id == user_id).first()
            return user.to_dict()
        """,
        vulnerability_type="idor",
        severity=7.5,
        target_id="target-001",
        target_name="example-app.com",
        target_type="web_application",
        proof_of_concept="GET /api/users/123 -> Returns admin user data",
        impact="Attackers can access sensitive PII of all users",
    )
    
    # Analyze the finding
    analysis = await engine.analyze_vulnerability(finding)
    
    print(f"\n📊 Analysis Results:")
    print(f"  • Vulnerability Types: {[v.value for v in analysis.vulnerability_types]}")
    print(f"  • Severity Score: {analysis.severity_score:.1f}/10")
    print(f"  • CVSS Score: {analysis.cvss_score:.1f}")
    print(f"  • Patterns Matched: {len(analysis.patterns_matched)}")
    print(f"  • Similar Findings: {len(analysis.similar_findings)}")
    
    if analysis.recommendations:
        print(f"\n💡 Recommendations:")
        for i, rec in enumerate(analysis.recommendations, 1):
            print(f"  {i}. {rec}")
    
    # Store the finding
    await engine.knowledge_base.store_finding(finding)
    print("\n✅ Finding stored in knowledge base")
    
    # Example 2: Learn from bug bounty submission
    print("\n" + "=" * 60)
    print("Example 2: Learn from Bug Bounty Submission")
    print("=" * 60)
    
    submission = BugBountyReport(
        id="sub-001",
        target_id="target-001",
        finding_id="demo-001",
        vulnerability_type=VulnerabilityType.IDOR,
        severity="high",
        bounty_awarded=1500,
        time_to_discovery=3600,  # 1 hour
        time_to_report=1800,     # 30 minutes
        accepted=True,
        feedback="Excellent find! Clear PoC and good impact description.",
        submission_date=datetime.utcnow(),
    )
    
    await engine.learn_from_submission(submission)
    
    print(f"\n💰 Submission Results:")
    print(f"  • Status: {'✅ Accepted' if submission.accepted else '❌ Rejected'}")
    print(f"  • Bounty: ${submission.bounty_awarded}")
    print(f"  • Time to Discovery: {submission.time_to_discovery // 60} minutes")
    print(f"  • Time to Report: {submission.time_to_report // 60} minutes")
    print(f"  • Feedback: {submission.feedback}")
    
    # Example 3: Predict vulnerabilities for a new target
    print("\n" + "=" * 60)
    print("Example 3: Predict Vulnerabilities for New Target")
    print("=" * 60)
    
    target = Target(
        id="target-002",
        name="api.example-bank.com",
        type=TargetType.API,
        platform="Node.js",
        technologies=["Express", "MongoDB", "Redis"],
        scope=[
            "https://api.example-bank.com/*",
            "https://accounts.example-bank.com/*"
        ],
        bounty_range=(1000, 10000),
    )
    
    prediction = await engine.predict_vulnerability(target)
    
    print(f"\n🎯 Prediction for {target.name}:")
    print(f"  • Predicted Vulnerability: {prediction.vulnerability_type.value}")
    print(f"  • Confidence: {prediction.confidence:.0%}")
    print(f"  • Estimated Severity: {prediction.severity_estimate:.1f}/10")
    print(f"  • Success Probability: {prediction.success_probability:.0%}")
    
    if prediction.recommended_vectors:
        print(f"\n⚔️  Recommended Attack Vectors:")
        for i, vector in enumerate(prediction.recommended_vectors[:5], 1):
            print(f"  {i}. {vector.name}")
            print(f"     Success Rate: {vector.success_rate:.0%}")
            print(f"     Effort: {vector.effort_estimate}/10")
    
    print(f"\n📝 Reasoning:")
    print(f"{prediction.reasoning}")
    
    # Example 4: Get success metrics
    print("\n" + "=" * 60)
    print("Example 4: Success Metrics")
    print("=" * 60)
    
    metrics = await engine.get_success_metrics(days=30)
    
    print(f"\n📈 30-Day Performance Metrics:")
    print(f"  • Total Findings: {metrics.total_findings}")
    print(f"  • Successful Submissions: {metrics.successful_submissions}")
    print(f"  • Total Bounty Earned: ${metrics.total_bounty_earned}")
    print(f"  • Average Severity: {metrics.average_severity:.1f}/10")
    print(f"  • Prediction Accuracy: {metrics.prediction_accuracy:.0%}")
    print(f"  • Pattern Match Rate: {metrics.pattern_match_rate:.0%}")
    
    if metrics.top_vulnerability_types:
        print(f"\n🔝 Top Vulnerability Types:")
        for vuln_type, count in metrics.top_vulnerability_types:
            print(f"  • {vuln_type}: {count} findings")
    
    print(f"\n🤖 Model Performance:")
    for model, accuracy in metrics.model_performance.items():
        print(f"  • {model}: {accuracy:.0%}")
    
    # Example 5: Knowledge base statistics
    print("\n" + "=" * 60)
    print("Example 5: Knowledge Base Statistics")
    print("=" * 60)
    
    kb_stats = await engine.knowledge_base.get_statistics()
    
    print(f"\n📚 Knowledge Base:")
    print(f"  • Total Findings: {kb_stats['total_findings']}")
    print(f"  • Validated Findings: {kb_stats['validated_findings']}")
    print(f"  • Total Bounty: ${kb_stats['total_bounty_earned']}")
    print(f"  • Pattern Signatures: {kb_stats['total_patterns']}")
    print(f"  • Exploit Chains: {kb_stats['total_exploit_chains']}")
    print(f"  • Attack Vectors: {kb_stats['total_attack_vectors']}")
    
    # Cleanup
    await engine.stop()
    print("\n✅ Intelligence engine stopped")
    print("\n🎉 Demo complete!")


if __name__ == "__main__":
    asyncio.run(main())
