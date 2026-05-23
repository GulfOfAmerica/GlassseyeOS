"""Pattern recognition for vulnerability detection

This module implements pattern extraction and matching for identifying
vulnerability signatures in code and behavior.
"""

import re
import hashlib
import logging
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class PatternType(str, Enum):
    """Types of vulnerability patterns"""
    CODE_SIGNATURE = "code_signature"
    API_BEHAVIOR = "api_behavior"
    DATA_FLOW = "data_flow"
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    INPUT_VALIDATION = "input_validation"
    CRYPTOGRAPHIC = "cryptographic"
    CONTRACT_BYTECODE = "contract_bytecode"
    NETWORK_TRAFFIC = "network_traffic"


@dataclass
class Pattern:
    """Represents a vulnerability pattern"""
    id: str
    type: PatternType
    signature: str
    description: str
    severity: float
    confidence: float
    regex_pattern: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Match:
    """Pattern match result"""
    pattern_id: str
    pattern_type: PatternType
    confidence: float
    location: str
    context: str
    matched_text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class PatternRecognizer:
    """
    Recognizes vulnerability patterns in code and behavior.
    
    Uses regex, keyword analysis, and structural pattern matching
    to identify known vulnerability signatures.
    """
    
    def __init__(self):
        self.patterns: Dict[str, Pattern] = {}
        self._load_default_patterns()
        logger.info(f"Pattern recognizer initialized with {len(self.patterns)} patterns")
    
    def extract_patterns(self, code: str, context: str = "") -> List[Pattern]:
        """
        Extract patterns from code or behavior data.
        
        Args:
            code: Source code or data to analyze
            context: Additional context (file path, API endpoint, etc.)
            
        Returns:
            List of extracted patterns
        """
        if not code:
            return []
        
        extracted = []
        
        extracted.extend(self._extract_code_patterns(code))
        extracted.extend(self._extract_api_patterns(code))
        extracted.extend(self._extract_auth_patterns(code))
        extracted.extend(self._extract_crypto_patterns(code))
        extracted.extend(self._extract_input_validation_patterns(code))
        
        if "solidity" in context.lower() or "pragma" in code.lower():
            extracted.extend(self._extract_smart_contract_patterns(code))
        
        logger.debug(f"Extracted {len(extracted)} patterns from code")
        return extracted
    
    def match_vulnerabilities(self, patterns: List[Pattern]) -> List[Match]:
        """
        Match extracted patterns against known vulnerability signatures.
        
        Args:
            patterns: List of extracted patterns
            
        Returns:
            List of matched vulnerability patterns with confidence scores
        """
        matches = []
        
        for pattern in patterns:
            for known_id, known_pattern in self.patterns.items():
                if self._patterns_match(pattern, known_pattern):
                    match = Match(
                        pattern_id=known_id,
                        pattern_type=known_pattern.type,
                        confidence=self._calculate_match_confidence(pattern, known_pattern),
                        location=pattern.metadata.get("location", "unknown"),
                        context=pattern.description,
                        matched_text=pattern.signature[:200],
                        metadata={
                            "severity": known_pattern.severity,
                            "keywords": pattern.keywords,
                        }
                    )
                    matches.append(match)
        
        matches.sort(key=lambda m: m.confidence, reverse=True)
        
        logger.debug(f"Found {len(matches)} vulnerability matches")
        return matches
    
    def score_confidence(self, match: Match) -> float:
        """
        Calculate confidence score for a pattern match.
        
        Args:
            match: The pattern match to score
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        base_confidence = match.confidence
        
        context_boost = 0.0
        if match.metadata.get("severity", 0) > 7.0:
            context_boost += 0.1
        
        keyword_count = len(match.metadata.get("keywords", []))
        if keyword_count > 3:
            context_boost += 0.05
        
        final_confidence = min(base_confidence + context_boost, 1.0)
        return final_confidence
    
    def add_pattern(self, pattern: Pattern) -> None:
        """Add a new pattern to the recognizer"""
        self.patterns[pattern.id] = pattern
        logger.debug(f"Added pattern: {pattern.id}")
    
    def _load_default_patterns(self) -> None:
        """Load default vulnerability patterns"""
        
        # IDOR patterns
        self.patterns["idor_sequential_id"] = Pattern(
            id="idor_sequential_id",
            type=PatternType.AUTHORIZATION,
            signature="sequential_id_without_auth",
            description="Sequential ID access without authorization check",
            severity=7.5,
            confidence=0.8,
            regex_pattern=r'(user_id|account_id|order_id)\s*=\s*\d+',
            keywords=["id", "user", "account", "order"],
        )
        
        self.patterns["idor_direct_reference"] = Pattern(
            id="idor_direct_reference",
            type=PatternType.AUTHORIZATION,
            signature="direct_object_reference",
            description="Direct object reference without ownership check",
            severity=8.0,
            confidence=0.85,
            regex_pattern=r'(get|fetch|load)\w*\(\s*id\s*\)',
            keywords=["get", "fetch", "load", "id"],
        )
        
        # SQL Injection patterns
        self.patterns["sqli_string_concat"] = Pattern(
            id="sqli_string_concat",
            type=PatternType.INPUT_VALIDATION,
            signature="sql_string_concatenation",
            description="SQL query with string concatenation",
            severity=9.0,
            confidence=0.9,
            regex_pattern=r'(SELECT|INSERT|UPDATE|DELETE).*\+.*\$',
            keywords=["SELECT", "INSERT", "query", "concat"],
        )
        
        # XSS patterns
        self.patterns["xss_unescaped_output"] = Pattern(
            id="xss_unescaped_output",
            type=PatternType.INPUT_VALIDATION,
            signature="unescaped_html_output",
            description="Unescaped user input in HTML output",
            severity=7.0,
            confidence=0.75,
            regex_pattern=r'(innerHTML|outerHTML)\s*=\s*(?!.*escape)',
            keywords=["innerHTML", "outerHTML", "html"],
        )
        
        # Authentication bypass patterns
        self.patterns["auth_bypass_comment"] = Pattern(
            id="auth_bypass_comment",
            type=PatternType.AUTHENTICATION,
            signature="auth_check_commented",
            description="Authentication check commented out or disabled",
            severity=9.5,
            confidence=0.95,
            regex_pattern=r'//(.*)(auth|login|verify)',
            keywords=["auth", "login", "verify", "comment"],
        )
        
        # Reentrancy patterns (Smart Contracts)
        self.patterns["reentrancy_external_call"] = Pattern(
            id="reentrancy_external_call",
            type=PatternType.CONTRACT_BYTECODE,
            signature="external_call_before_state",
            description="External call before state update (reentrancy risk)",
            severity=9.0,
            confidence=0.85,
            regex_pattern=r'\.call.*\n.*\w+\s*=',
            keywords=["call", "transfer", "send", "state"],
        )
        
        # Access control patterns
        self.patterns["access_missing_modifier"] = Pattern(
            id="access_missing_modifier",
            type=PatternType.AUTHORIZATION,
            signature="missing_access_modifier",
            description="Function missing access control modifier",
            severity=8.0,
            confidence=0.8,
            regex_pattern=r'function\s+\w+\s*\([^)]*\)\s*public',
            keywords=["function", "public", "modifier"],
        )
        
        # Cryptographic weaknesses
        self.patterns["crypto_weak_random"] = Pattern(
            id="crypto_weak_random",
            type=PatternType.CRYPTOGRAPHIC,
            signature="weak_randomness",
            description="Use of weak randomness source",
            severity=7.5,
            confidence=0.8,
            regex_pattern=r'(Math\.random|block\.timestamp|block\.number)',
            keywords=["random", "timestamp", "blockhash"],
        )
        
        # Integer overflow patterns
        self.patterns["int_overflow_unchecked"] = Pattern(
            id="int_overflow_unchecked",
            type=PatternType.CODE_SIGNATURE,
            signature="unchecked_arithmetic",
            description="Unchecked arithmetic operations",
            severity=7.0,
            confidence=0.75,
            regex_pattern=r'(\+|\-|\*)\s*(?!.*require|.*assert)',
            keywords=["arithmetic", "unchecked", "overflow"],
        )
        
        # API authorization patterns
        self.patterns["api_missing_auth"] = Pattern(
            id="api_missing_auth",
            type=PatternType.API_BEHAVIOR,
            signature="api_no_auth_header",
            description="API endpoint without authentication check",
            severity=8.5,
            confidence=0.8,
            regex_pattern=r'@(Get|Post|Put|Delete).*\n(?!.*@Auth|.*require.*auth)',
            keywords=["api", "endpoint", "auth", "route"],
        )
        
        logger.debug(f"Loaded {len(self.patterns)} default patterns")
    
    def _extract_code_patterns(self, code: str) -> List[Pattern]:
        """Extract code signature patterns"""
        patterns = []
        
        # Detect dangerous functions
        dangerous_funcs = ["eval", "exec", "system", "shell_exec", "passthru"]
        for func in dangerous_funcs:
            if func in code.lower():
                pattern = Pattern(
                    id=self._generate_pattern_id(f"dangerous_{func}"),
                    type=PatternType.CODE_SIGNATURE,
                    signature=f"dangerous_function_{func}",
                    description=f"Use of dangerous function: {func}",
                    severity=8.0,
                    confidence=0.85,
                    keywords=[func, "dangerous", "injection"],
                )
                patterns.append(pattern)
        
        # Detect hardcoded secrets
        secret_patterns = [
            (r'password\s*=\s*["\'][\w]+["\']', "hardcoded_password"),
            (r'api[_-]?key\s*=\s*["\'][\w]+["\']', "hardcoded_api_key"),
            (r'secret\s*=\s*["\'][\w]+["\']', "hardcoded_secret"),
        ]
        
        for regex, name in secret_patterns:
            matches = re.finditer(regex, code, re.IGNORECASE)
            for match in matches:
                pattern = Pattern(
                    id=self._generate_pattern_id(name),
                    type=PatternType.CODE_SIGNATURE,
                    signature=name,
                    description=f"Hardcoded secret detected: {name}",
                    severity=7.0,
                    confidence=0.9,
                    regex_pattern=regex,
                    keywords=["secret", "hardcoded", "credential"],
                    metadata={"location": f"line {code[:match.start()].count(chr(10)) + 1}"}
                )
                patterns.append(pattern)
        
        return patterns
    
    def _extract_api_patterns(self, code: str) -> List[Pattern]:
        """Extract API behavior patterns"""
        patterns = []
        
        # API endpoint patterns
        api_keywords = ["@route", "@get", "@post", "@api", "app.get", "app.post"]
        
        for keyword in api_keywords:
            if keyword.lower() in code.lower():
                # Check if auth is missing
                lines = code.split('\n')
                for i, line in enumerate(lines):
                    if keyword.lower() in line.lower():
                        # Check next 5 lines for auth
                        auth_found = any(
                            "auth" in lines[j].lower() or "require" in lines[j].lower()
                            for j in range(i, min(i + 5, len(lines)))
                        )
                        
                        if not auth_found:
                            pattern = Pattern(
                                id=self._generate_pattern_id(f"api_no_auth_{i}"),
                                type=PatternType.API_BEHAVIOR,
                                signature="api_endpoint_no_auth",
                                description="API endpoint without authentication",
                                severity=8.0,
                                confidence=0.7,
                                keywords=["api", "auth", "endpoint"],
                                metadata={"location": f"line {i + 1}"}
                            )
                            patterns.append(pattern)
        
        return patterns
    
    def _extract_auth_patterns(self, code: str) -> List[Pattern]:
        """Extract authentication/authorization patterns"""
        patterns = []
        
        # Check for commented auth
        auth_comment_pattern = r'//\s*(auth|login|verify|check.*auth)'
        matches = re.finditer(auth_comment_pattern, code, re.IGNORECASE)
        
        for match in matches:
            pattern = Pattern(
                id=self._generate_pattern_id(f"auth_commented_{match.start()}"),
                type=PatternType.AUTHENTICATION,
                signature="commented_auth_check",
                description="Authentication check commented out",
                severity=9.0,
                confidence=0.95,
                keywords=["auth", "commented", "disabled"],
                metadata={"matched_text": match.group()}
            )
            patterns.append(pattern)
        
        # Check for weak auth comparison
        weak_auth_patterns = [
            r'password\s*==\s*["\']',
            r'if.*username.*==.*["\']',
            r'token\s*==\s*["\']',
        ]
        
        for regex in weak_auth_patterns:
            if re.search(regex, code, re.IGNORECASE):
                pattern = Pattern(
                    id=self._generate_pattern_id(f"weak_auth_{hashlib.md5(regex.encode()).hexdigest()[:8]}"),
                    type=PatternType.AUTHENTICATION,
                    signature="weak_authentication",
                    description="Weak authentication comparison",
                    severity=7.5,
                    confidence=0.8,
                    keywords=["auth", "weak", "comparison"],
                )
                patterns.append(pattern)
        
        return patterns
    
    def _extract_crypto_patterns(self, code: str) -> List[Pattern]:
        """Extract cryptographic weakness patterns"""
        patterns = []
        
        weak_crypto = [
            ("md5", 6.0),
            ("sha1", 5.0),
            ("des", 8.0),
            ("rc4", 8.0),
        ]
        
        for algo, severity in weak_crypto:
            if algo in code.lower():
                pattern = Pattern(
                    id=self._generate_pattern_id(f"weak_crypto_{algo}"),
                    type=PatternType.CRYPTOGRAPHIC,
                    signature=f"weak_algorithm_{algo}",
                    description=f"Use of weak cryptographic algorithm: {algo.upper()}",
                    severity=severity,
                    confidence=0.9,
                    keywords=[algo, "crypto", "weak"],
                )
                patterns.append(pattern)
        
        return patterns
    
    def _extract_input_validation_patterns(self, code: str) -> List[Pattern]:
        """Extract input validation patterns"""
        patterns = []
        
        # SQL injection indicators
        sql_concat_pattern = r'(SELECT|INSERT|UPDATE|DELETE).*\+.*\$'
        if re.search(sql_concat_pattern, code, re.IGNORECASE):
            pattern = Pattern(
                id=self._generate_pattern_id("sqli_concat"),
                type=PatternType.INPUT_VALIDATION,
                signature="sql_injection_risk",
                description="SQL query with string concatenation",
                severity=9.0,
                confidence=0.85,
                keywords=["sql", "injection", "concat"],
            )
            patterns.append(pattern)
        
        # XSS indicators
        xss_patterns = [
            (r'innerHTML\s*=.*\$', "innerHTML assignment"),
            (r'document\.write\(.*\$', "document.write with variable"),
            (r'eval\(', "eval usage"),
        ]
        
        for regex, desc in xss_patterns:
            if re.search(regex, code, re.IGNORECASE):
                pattern = Pattern(
                    id=self._generate_pattern_id(f"xss_{hashlib.md5(desc.encode()).hexdigest()[:8]}"),
                    type=PatternType.INPUT_VALIDATION,
                    signature="xss_risk",
                    description=f"XSS risk: {desc}",
                    severity=7.5,
                    confidence=0.75,
                    keywords=["xss", "injection", "html"],
                )
                patterns.append(pattern)
        
        return patterns
    
    def _extract_smart_contract_patterns(self, code: str) -> List[Pattern]:
        """Extract smart contract specific patterns"""
        patterns = []
        
        # Reentrancy
        if re.search(r'\.call.*value', code, re.IGNORECASE):
            # Check if state is updated after call
            lines = code.split('\n')
            for i, line in enumerate(lines):
                if '.call' in line.lower() and 'value' in line.lower():
                    # Check if next 3 lines have state update
                    state_after = any(
                        '=' in lines[j] and not 'require' in lines[j]
                        for j in range(i + 1, min(i + 4, len(lines)))
                    )
                    
                    if state_after:
                        pattern = Pattern(
                            id=self._generate_pattern_id(f"reentrancy_{i}"),
                            type=PatternType.CONTRACT_BYTECODE,
                            signature="reentrancy_risk",
                            description="Potential reentrancy vulnerability",
                            severity=9.0,
                            confidence=0.8,
                            keywords=["reentrancy", "call", "state"],
                            metadata={"location": f"line {i + 1}"}
                        )
                        patterns.append(pattern)
        
        # Integer overflow (pre Solidity 0.8)
        if re.search(r'pragma solidity \^0\.[0-7]', code):
            # Check for unchecked arithmetic
            if re.search(r'(\+|\-|\*)\s*(?!.*SafeMath)', code):
                pattern = Pattern(
                    id=self._generate_pattern_id("overflow_risk"),
                    type=PatternType.CONTRACT_BYTECODE,
                    signature="integer_overflow_risk",
                    description="Unchecked arithmetic in old Solidity version",
                    severity=7.0,
                    confidence=0.75,
                    keywords=["overflow", "arithmetic", "unchecked"],
                )
                patterns.append(pattern)
        
        # Access control
        public_funcs = re.finditer(r'function\s+(\w+)\s*\([^)]*\)\s*public', code)
        for match in public_funcs:
            func_name = match.group(1)
            # Check if sensitive name without modifier
            sensitive = ["withdraw", "transfer", "setOwner", "destroy", "kill"]
            if any(s in func_name.lower() for s in sensitive):
                # Check for modifier
                full_line = code[match.start():match.end() + 100]
                if not re.search(r'(onlyOwner|onlyAdmin|require)', full_line):
                    pattern = Pattern(
                        id=self._generate_pattern_id(f"access_control_{func_name}"),
                        type=PatternType.AUTHORIZATION,
                        signature="missing_access_control",
                        description=f"Sensitive function without access control: {func_name}",
                        severity=8.5,
                        confidence=0.85,
                        keywords=["access", "control", "modifier"],
                        metadata={"function": func_name}
                    )
                    patterns.append(pattern)
        
        return patterns
    
    def _patterns_match(self, pattern: Pattern, known_pattern: Pattern) -> bool:
        """Check if two patterns match"""
        # Match by type
        if pattern.type != known_pattern.type:
            return False
        
        # Match by signature similarity
        if pattern.signature == known_pattern.signature:
            return True
        
        # Match by keywords
        common_keywords = set(pattern.keywords) & set(known_pattern.keywords)
        if len(common_keywords) >= 2:
            return True
        
        # Match by regex
        if known_pattern.regex_pattern:
            if re.search(known_pattern.regex_pattern, pattern.signature, re.IGNORECASE):
                return True
        
        return False
    
    def _calculate_match_confidence(self, pattern: Pattern, known_pattern: Pattern) -> float:
        """Calculate confidence for a pattern match"""
        confidence = known_pattern.confidence
        
        # Boost if exact signature match
        if pattern.signature == known_pattern.signature:
            confidence = min(confidence + 0.1, 1.0)
        
        # Boost based on keyword overlap
        common_keywords = set(pattern.keywords) & set(known_pattern.keywords)
        keyword_boost = len(common_keywords) * 0.05
        confidence = min(confidence + keyword_boost, 1.0)
        
        return confidence
    
    def _generate_pattern_id(self, base: str) -> str:
        """Generate unique pattern ID"""
        return f"{base}_{hashlib.md5(base.encode()).hexdigest()[:8]}"
