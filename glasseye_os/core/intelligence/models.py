"""ML models for vulnerability prediction and classification

This module implements four ML models:
1. VulnerabilityClassifier - Classifies vulnerability types
2. SeverityPredictor - Predicts severity scores
3. TargetPriorityRanker - Ranks target priority
4. ExploitSuccessEstimator - Estimates exploit success probability
"""

import pickle
import logging
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass

try:
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
    from sklearn.linear_model import LogisticRegression
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import LabelEncoder, StandardScaler
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, f1_score, mean_squared_error
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    logging.warning("scikit-learn not available, using fallback models")

logger = logging.getLogger(__name__)


@dataclass
class ModelPerformance:
    """Model performance metrics"""
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    training_samples: int
    last_trained: str


class BaseMLModel:
    """Base class for ML models"""
    
    def __init__(self, model_dir: Path, model_name: str):
        self.model_dir = Path(model_dir)
        self.model_name = model_name
        self.model_path = self.model_dir / f"{model_name}.pkl"
        self.scaler_path = self.model_dir / f"{model_name}_scaler.pkl"
        self.encoder_path = self.model_dir / f"{model_name}_encoder.pkl"
        
        self.model = None
        self.scaler = None
        self.encoder = None
        self.is_trained = False
        
        self.model_dir.mkdir(parents=True, exist_ok=True)
    
    async def load(self) -> bool:
        """Load trained model from disk"""
        try:
            if self.model_path.exists():
                with open(self.model_path, 'rb') as f:
                    self.model = pickle.load(f)
                
                if self.scaler_path.exists():
                    with open(self.scaler_path, 'rb') as f:
                        self.scaler = pickle.load(f)
                
                if self.encoder_path.exists():
                    with open(self.encoder_path, 'rb') as f:
                        self.encoder = pickle.load(f)
                
                self.is_trained = True
                logger.info(f"Loaded model: {self.model_name}")
                return True
        except Exception as e:
            logger.error(f"Failed to load model {self.model_name}: {e}")
        
        return False
    
    async def save(self) -> None:
        """Save trained model to disk"""
        try:
            with open(self.model_path, 'wb') as f:
                pickle.dump(self.model, f)
            
            if self.scaler:
                with open(self.scaler_path, 'wb') as f:
                    pickle.dump(self.scaler, f)
            
            if self.encoder:
                with open(self.encoder_path, 'wb') as f:
                    pickle.dump(self.encoder, f)
            
            logger.info(f"Saved model: {self.model_name}")
        except Exception as e:
            logger.error(f"Failed to save model {self.model_name}: {e}")
    
    def _extract_features(self, data: Any) -> np.ndarray:
        """Extract features from data (to be implemented by subclasses)"""
        raise NotImplementedError
    
    async def get_accuracy(self) -> float:
        """Get model accuracy (placeholder)"""
        return 0.75 if self.is_trained else 0.0


class VulnerabilityClassifier(BaseMLModel):
    """
    Classifies vulnerability types from code snippets and metadata.
    
    Uses Random Forest classifier with TF-IDF text features.
    """
    
    def __init__(self, model_dir: Path):
        super().__init__(model_dir, "vulnerability_classifier")
        self.vectorizer = TfidfVectorizer(max_features=1000) if SKLEARN_AVAILABLE else None
        self.vectorizer_path = self.model_dir / f"{self.model_name}_vectorizer.pkl"
    
    async def load(self) -> bool:
        """Load model and vectorizer"""
        loaded = await super().load()
        
        if loaded and self.vectorizer_path.exists():
            try:
                with open(self.vectorizer_path, 'rb') as f:
                    self.vectorizer = pickle.load(f)
            except Exception as e:
                logger.error(f"Failed to load vectorizer: {e}")
        
        return loaded
    
    async def save(self) -> None:
        """Save model and vectorizer"""
        await super().save()
        
        if self.vectorizer:
            try:
                with open(self.vectorizer_path, 'wb') as f:
                    pickle.dump(self.vectorizer, f)
            except Exception as e:
                logger.error(f"Failed to save vectorizer: {e}")
    
    async def train(self, findings: List[Any]) -> None:
        """
        Train the vulnerability classifier.
        
        Args:
            findings: List of Finding objects with validation data
        """
        if not SKLEARN_AVAILABLE or not findings:
            logger.warning(f"Cannot train: sklearn={SKLEARN_AVAILABLE}, samples={len(findings)}")
            return
        
        logger.info(f"Training vulnerability classifier on {len(findings)} findings")
        
        # Extract features and labels
        texts = []
        labels = []
        
        for finding in findings:
            text = f"{finding.title} {finding.description} {finding.code or ''}"
            texts.append(text)
            labels.append(finding.vulnerability_type or "unknown")
        
        # Encode labels
        self.encoder = LabelEncoder()
        y = self.encoder.fit_transform(labels)
        
        # Vectorize text
        X = self.vectorizer.fit_transform(texts)
        
        # Train model
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=20,
            random_state=42,
            n_jobs=-1
        )
        self.model.fit(X, y)
        
        self.is_trained = True
        await self.save()
        
        logger.info(f"Vulnerability classifier trained with {len(self.encoder.classes_)} classes")
    
    async def predict(self, finding: Any) -> List[Any]:
        """
        Predict vulnerability types for a finding.
        
        Args:
            finding: Finding object to classify
            
        Returns:
            List of predicted vulnerability types
        """
        if not self.is_trained:
            # Fallback: simple keyword-based classification
            return self._fallback_predict(finding)
        
        try:
            text = f"{finding.title} {finding.description} {finding.code or ''}"
            X = self.vectorizer.transform([text])
            prediction = self.model.predict(X)
            vuln_type = self.encoder.inverse_transform(prediction)[0]
            
            # Import here to avoid circular dependency
            from glasseye_os.core.intelligence.engine import VulnerabilityType
            
            try:
                return [VulnerabilityType(vuln_type)]
            except ValueError:
                return [VulnerabilityType.UNKNOWN]
                
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return self._fallback_predict(finding)
    
    async def predict_from_target(self, target_features: Dict[str, Any]) -> Any:
        """Predict vulnerability type from target features"""
        from glasseye_os.core.intelligence.engine import VulnerabilityType
        
        target_type = target_features.get("type", "unknown")
        technologies = target_features.get("technologies", [])
        
        # Simple heuristic prediction
        if target_type == "smart_contract":
            return VulnerabilityType.REENTRANCY
        elif target_type == "api":
            return VulnerabilityType.IDOR
        elif "react" in technologies or "vue" in technologies:
            return VulnerabilityType.XSS
        else:
            return VulnerabilityType.UNKNOWN
    
    async def update(self, findings: List[Any]) -> None:
        """Incrementally update the model with new findings"""
        if len(findings) >= 10:
            await self.train(findings)
    
    def _fallback_predict(self, finding: Any) -> List[Any]:
        """Fallback keyword-based prediction"""
        from glasseye_os.core.intelligence.engine import VulnerabilityType
        
        text = f"{finding.title} {finding.description}".lower()
        
        if "idor" in text or "authorization" in text:
            return [VulnerabilityType.IDOR]
        elif "xss" in text or "script" in text:
            return [VulnerabilityType.XSS]
        elif "sql" in text or "injection" in text:
            return [VulnerabilityType.SQLI]
        elif "reentrancy" in text or "reenter" in text:
            return [VulnerabilityType.REENTRANCY]
        elif "auth" in text or "login" in text:
            return [VulnerabilityType.AUTHENTICATION_BYPASS]
        else:
            return [VulnerabilityType.UNKNOWN]


class SeverityPredictor(BaseMLModel):
    """
    Predicts severity scores for vulnerabilities.
    
    Uses Gradient Boosting regression to predict CVSS-style scores.
    """
    
    def __init__(self, model_dir: Path):
        super().__init__(model_dir, "severity_predictor")
    
    async def train(self, findings: List[Any]) -> None:
        """Train the severity predictor"""
        if not SKLEARN_AVAILABLE or not findings:
            return
        
        logger.info(f"Training severity predictor on {len(findings)} findings")
        
        # Extract features
        X = []
        y = []
        
        for finding in findings:
            features = self._extract_features(finding)
            if features is not None and finding.severity is not None:
                X.append(features)
                y.append(finding.severity)
        
        if len(X) < 5:
            logger.warning("Insufficient training data for severity predictor")
            return
        
        X = np.array(X)
        y = np.array(y)
        
        # Scale features
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        self.model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            random_state=42
        )
        self.model.fit(X_scaled, y)
        
        self.is_trained = True
        await self.save()
        
        logger.info("Severity predictor trained")
    
    async def predict(self, finding: Any) -> float:
        """Predict severity score for a finding"""
        if not self.is_trained:
            return self._fallback_predict(finding)
        
        try:
            features = self._extract_features(finding)
            if features is None:
                return self._fallback_predict(finding)
            
            X = np.array([features])
            X_scaled = self.scaler.transform(X)
            prediction = self.model.predict(X_scaled)[0]
            
            return float(np.clip(prediction, 0.0, 10.0))
            
        except Exception as e:
            logger.error(f"Severity prediction error: {e}")
            return self._fallback_predict(finding)
    
    async def predict_from_target(self, target_features: Dict[str, Any]) -> float:
        """Predict severity from target features"""
        target_type = target_features.get("type", "unknown")
        bounty_max = target_features.get("bounty_max", 0)
        
        # Higher bounties suggest higher severity expectations
        base_severity = 5.0
        if bounty_max > 10000:
            base_severity = 8.0
        elif bounty_max > 5000:
            base_severity = 7.0
        elif bounty_max > 1000:
            base_severity = 6.0
        
        return base_severity
    
    async def update(self, findings: List[Any]) -> None:
        """Update model with new findings"""
        if len(findings) >= 10:
            await self.train(findings)
    
    def _extract_features(self, finding: Any) -> Optional[np.ndarray]:
        """Extract numerical features from finding"""
        try:
            features = [
                len(finding.description) if finding.description else 0,
                len(finding.code) if finding.code else 0,
                1.0 if finding.proof_of_concept else 0.0,
                1.0 if finding.impact else 0.0,
                hash(finding.vulnerability_type or "") % 100,
                hash(finding.target_type or "") % 100,
            ]
            return np.array(features, dtype=float)
        except Exception as e:
            logger.error(f"Feature extraction error: {e}")
            return None
    
    def _fallback_predict(self, finding: Any) -> float:
        """Fallback heuristic severity prediction"""
        severity = 5.0
        
        if finding.vulnerability_type:
            vtype = finding.vulnerability_type.lower()
            if any(x in vtype for x in ["rce", "remote", "execution"]):
                severity = 9.5
            elif any(x in vtype for x in ["sql", "injection", "reentrancy"]):
                severity = 8.5
            elif any(x in vtype for x in ["idor", "auth"]):
                severity = 7.5
            elif any(x in vtype for x in ["xss", "csrf"]):
                severity = 6.5
        
        return severity


class TargetPriorityRanker(BaseMLModel):
    """
    Ranks target priority based on historical success rates and metadata.
    
    Outputs priority score from 0-100.
    """
    
    def __init__(self, model_dir: Path):
        super().__init__(model_dir, "priority_ranker")
    
    async def train(self, findings: List[Any]) -> None:
        """Train the priority ranker"""
        if not SKLEARN_AVAILABLE or not findings:
            return
        
        logger.info(f"Training priority ranker on {len(findings)} findings")
        
        # Group by target and calculate success metrics
        target_metrics: Dict[str, Dict[str, Any]] = {}
        
        for finding in findings:
            target_id = finding.target_id or "unknown"
            if target_id not in target_metrics:
                target_metrics[target_id] = {
                    "total": 0,
                    "successful": 0,
                    "total_bounty": 0,
                    "avg_severity": 0,
                }
            
            metrics = target_metrics[target_id]
            metrics["total"] += 1
            if finding.validated:
                metrics["successful"] += 1
            if finding.bounty_amount:
                metrics["total_bounty"] += finding.bounty_amount
            if finding.severity:
                metrics["avg_severity"] += finding.severity
        
        # Calculate priority scores
        X = []
        y = []
        
        for target_id, metrics in target_metrics.items():
            if metrics["total"] > 0:
                success_rate = metrics["successful"] / metrics["total"]
                avg_bounty = metrics["total_bounty"] / max(metrics["successful"], 1)
                avg_severity = metrics["avg_severity"] / metrics["total"]
                
                # Priority score calculation
                priority = (success_rate * 40) + (min(avg_bounty / 100, 30)) + (avg_severity * 3)
                
                features = [
                    success_rate,
                    avg_bounty,
                    avg_severity,
                    metrics["total"],
                    metrics["successful"],
                ]
                
                X.append(features)
                y.append(priority)
        
        if len(X) < 5:
            logger.warning("Insufficient data for priority ranker")
            return
        
        X = np.array(X)
        y = np.array(y)
        
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)
        
        self.model = GradientBoostingRegressor(
            n_estimators=100,
            max_depth=5,
            random_state=42
        )
        self.model.fit(X_scaled, y)
        
        self.is_trained = True
        await self.save()
        
        logger.info("Priority ranker trained")
    
    async def predict(self, target: Any) -> float:
        """Predict priority score for a target"""
        if not self.is_trained:
            return self._fallback_predict(target)
        
        try:
            # This is simplified - would need historical data
            features = self._extract_target_features(target)
            X = np.array([features])
            X_scaled = self.scaler.transform(X)
            prediction = self.model.predict(X_scaled)[0]
            
            return float(np.clip(prediction, 0.0, 100.0))
            
        except Exception as e:
            logger.error(f"Priority prediction error: {e}")
            return self._fallback_predict(target)
    
    async def update(self, findings: List[Any]) -> None:
        """Update model with new findings"""
        if len(findings) >= 10:
            await self.train(findings)
    
    def _extract_target_features(self, target: Any) -> np.ndarray:
        """Extract features from target"""
        bounty_max = getattr(target, 'bounty_range', (0, 0))[1]
        scope_size = len(getattr(target, 'scope', []))
        tech_count = len(getattr(target, 'technologies', []))
        
        return np.array([
            0.5,  # Default success rate
            bounty_max,
            7.0,  # Default severity
            10,  # Default total
            5,  # Default successful
        ], dtype=float)
    
    def _fallback_predict(self, target: Any) -> float:
        """Fallback heuristic priority"""
        priority = 50.0
        
        bounty_max = getattr(target, 'bounty_range', (0, 0))[1]
        if bounty_max > 10000:
            priority += 30
        elif bounty_max > 5000:
            priority += 20
        elif bounty_max > 1000:
            priority += 10
        
        return min(priority, 100.0)


class ExploitSuccessEstimator(BaseMLModel):
    """
    Estimates the probability of successful exploitation.
    
    Uses logistic regression to predict success probability (0-1).
    """
    
    def __init__(self, model_dir: Path):
        super().__init__(model_dir, "success_estimator")
    
    async def train(self, findings: List[Any]) -> None:
        """Train the success estimator"""
        if not SKLEARN_AVAILABLE or not findings:
            return
        
        logger.info(f"Training success estimator on {len(findings)} findings")
        
        X = []
        y = []
        
        for finding in findings:
            features = self._extract_finding_features(finding)
            if features is not None:
                X.append(features)
                y.append(1 if finding.validated else 0)
        
        if len(X) < 5:
            logger.warning("Insufficient data for success estimator")
            return
        
        X = np.array(X)
        y = np.array(y)
        
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)
        
        self.model = LogisticRegression(random_state=42, max_iter=1000)
        self.model.fit(X_scaled, y)
        
        self.is_trained = True
        await self.save()
        
        logger.info("Success estimator trained")
    
    async def predict(
        self,
        target_features: Dict[str, Any],
        vuln_type: Any,
        attack_vectors: List[Any]
    ) -> float:
        """Predict success probability"""
        if not self.is_trained:
            return self._fallback_predict(target_features, vuln_type, attack_vectors)
        
        try:
            features = self._extract_prediction_features(
                target_features, vuln_type, attack_vectors
            )
            X = np.array([features])
            X_scaled = self.scaler.transform(X)
            probability = self.model.predict_proba(X_scaled)[0][1]
            
            return float(probability)
            
        except Exception as e:
            logger.error(f"Success estimation error: {e}")
            return self._fallback_predict(target_features, vuln_type, attack_vectors)
    
    async def update(self, findings: List[Any]) -> None:
        """Update model with new findings"""
        if len(findings) >= 10:
            await self.train(findings)
    
    def _extract_finding_features(self, finding: Any) -> Optional[np.ndarray]:
        """Extract features from finding"""
        try:
            features = [
                finding.severity or 5.0,
                len(finding.description) if finding.description else 0,
                1.0 if finding.proof_of_concept else 0.0,
                1.0 if finding.code else 0.0,
                hash(finding.vulnerability_type or "") % 100,
            ]
            return np.array(features, dtype=float)
        except Exception:
            return None
    
    def _extract_prediction_features(
        self,
        target_features: Dict[str, Any],
        vuln_type: Any,
        attack_vectors: List[Any]
    ) -> np.ndarray:
        """Extract features for prediction"""
        bounty_max = target_features.get("bounty_max", 0)
        scope_size = target_features.get("scope_size", 0)
        
        avg_vector_success = 0.5
        if attack_vectors:
            avg_vector_success = sum(
                getattr(v, 'success_rate', 0.5) for v in attack_vectors
            ) / len(attack_vectors)
        
        return np.array([
            7.0,  # Default severity
            500,  # Default description length
            1.0,  # Has PoC
            1.0,  # Has code
            hash(str(vuln_type)) % 100,
        ], dtype=float)
    
    def _fallback_predict(
        self,
        target_features: Dict[str, Any],
        vuln_type: Any,
        attack_vectors: List[Any]
    ) -> float:
        """Fallback heuristic success prediction"""
        base_prob = 0.3
        
        bounty_max = target_features.get("bounty_max", 0)
        if bounty_max > 5000:
            base_prob += 0.2
        
        if attack_vectors:
            avg_success = sum(
                getattr(v, 'success_rate', 0.5) for v in attack_vectors
            ) / len(attack_vectors)
            base_prob = (base_prob + avg_success) / 2
        
        return min(base_prob, 1.0)
