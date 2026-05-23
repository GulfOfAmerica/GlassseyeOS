"""Knowledge base for storing and querying vulnerability findings

This module implements a SQLite-based knowledge base for storing vulnerability
findings, exploit data, and historical bug bounty submissions.
"""

import sqlite3
import json
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict, field
from datetime import datetime
from pathlib import Path
from enum import Enum

logger = logging.getLogger(__name__)


class FindingStatus(str, Enum):
    """Status of a finding"""
    DISCOVERED = "discovered"
    VALIDATED = "validated"
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    DUPLICATE = "duplicate"


@dataclass
class Finding:
    """Represents a vulnerability finding"""
    id: str
    title: str
    description: str
    vulnerability_type: Optional[str] = None
    severity: Optional[float] = None
    target_id: Optional[str] = None
    target_name: Optional[str] = None
    target_type: Optional[str] = None
    code: Optional[str] = None
    url: Optional[str] = None
    proof_of_concept: Optional[str] = None
    impact: Optional[str] = None
    remediation: Optional[str] = None
    status: FindingStatus = FindingStatus.DISCOVERED
    validated: bool = False
    bounty_amount: Optional[int] = None
    cve_id: Optional[str] = None
    cwe_id: Optional[str] = None
    discovered_at: datetime = field(default_factory=datetime.utcnow)
    submission_date: Optional[datetime] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExploitChain:
    """Represents an exploit chain"""
    id: str
    name: str
    description: str
    steps: List[str]
    vulnerability_types: List[str]
    target_types: List[str]
    success_rate: float
    difficulty: int
    metadata: Dict[str, Any] = field(default_factory=dict)


class KnowledgeBase:
    """
    SQLite-based knowledge base for vulnerability findings and exploit data.
    
    Provides storage, querying, and similarity search capabilities.
    """
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None
        logger.info(f"Knowledge base initialized at {db_path}")
    
    async def initialize(self) -> None:
        """Initialize the knowledge base and create schema"""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        
        await self._create_schema()
        logger.info("Knowledge base schema created")
    
    async def close(self) -> None:
        """Close the database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Knowledge base closed")
    
    async def _create_schema(self) -> None:
        """Create database schema"""
        cursor = self.conn.cursor()
        
        # Findings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS findings (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                vulnerability_type TEXT,
                severity REAL,
                target_id TEXT,
                target_name TEXT,
                target_type TEXT,
                code TEXT,
                url TEXT,
                proof_of_concept TEXT,
                impact TEXT,
                remediation TEXT,
                status TEXT DEFAULT 'discovered',
                validated INTEGER DEFAULT 0,
                bounty_amount INTEGER,
                cve_id TEXT,
                cwe_id TEXT,
                discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                submission_date TIMESTAMP,
                tags TEXT,
                metadata TEXT,
                UNIQUE(id)
            )
        """)
        
        # Exploit chains table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS exploit_chains (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                steps TEXT NOT NULL,
                vulnerability_types TEXT NOT NULL,
                target_types TEXT NOT NULL,
                success_rate REAL DEFAULT 0.5,
                difficulty INTEGER DEFAULT 5,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(id)
            )
        """)
        
        # CVE/CWE mapping table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cve_cwe_mapping (
                cve_id TEXT PRIMARY KEY,
                cwe_id TEXT,
                description TEXT,
                severity REAL,
                cvss_score REAL,
                exploit_available INTEGER DEFAULT 0,
                metadata TEXT,
                UNIQUE(cve_id)
            )
        """)
        
        # Attack vectors table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attack_vectors (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                target_type TEXT,
                vulnerability_type TEXT,
                success_count INTEGER DEFAULT 0,
                total_attempts INTEGER DEFAULT 0,
                avg_bounty INTEGER DEFAULT 0,
                templates TEXT,
                prerequisites TEXT,
                metadata TEXT,
                UNIQUE(id)
            )
        """)
        
        # Pattern signatures table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pattern_signatures (
                id TEXT PRIMARY KEY,
                pattern_type TEXT NOT NULL,
                signature TEXT NOT NULL,
                description TEXT,
                vulnerability_type TEXT,
                severity REAL,
                confidence REAL,
                match_count INTEGER DEFAULT 0,
                success_count INTEGER DEFAULT 0,
                regex_pattern TEXT,
                keywords TEXT,
                metadata TEXT,
                UNIQUE(id)
            )
        """)
        
        # Create indices for faster queries
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_findings_vuln_type ON findings(vulnerability_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_findings_target_type ON findings(target_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_findings_severity ON findings(severity DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_findings_validated ON findings(validated, bounty_amount DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_findings_discovered_at ON findings(discovered_at DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_attack_vectors_type ON attack_vectors(vulnerability_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_pattern_signatures_type ON pattern_signatures(vulnerability_type)")
        
        self.conn.commit()
    
    async def store_finding(self, finding: Finding) -> None:
        """Store a finding in the knowledge base"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO findings VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            finding.id,
            finding.title,
            finding.description,
            finding.vulnerability_type,
            finding.severity,
            finding.target_id,
            finding.target_name,
            finding.target_type,
            finding.code,
            finding.url,
            finding.proof_of_concept,
            finding.impact,
            finding.remediation,
            finding.status.value,
            1 if finding.validated else 0,
            finding.bounty_amount,
            finding.cve_id,
            finding.cwe_id,
            finding.discovered_at.isoformat(),
            finding.submission_date.isoformat() if finding.submission_date else None,
            json.dumps(finding.tags),
            json.dumps(finding.metadata),
        ))
        
        self.conn.commit()
        logger.debug(f"Stored finding: {finding.id}")
    
    async def get_finding(self, finding_id: str) -> Optional[Finding]:
        """Get a finding by ID"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM findings WHERE id = ?", (finding_id,))
        row = cursor.fetchone()
        
        if not row:
            return None
        
        return self._row_to_finding(row)
    
    async def update_finding(self, finding: Finding) -> None:
        """Update an existing finding"""
        await self.store_finding(finding)
    
    async def query_similar(self, finding: Finding, limit: int = 5) -> List[Finding]:
        """
        Query for similar findings based on vulnerability type, target type, and patterns.
        
        Args:
            finding: The finding to find similar matches for
            limit: Maximum number of similar findings to return
            
        Returns:
            List of similar findings, ordered by relevance
        """
        cursor = self.conn.cursor()
        
        # Query by vulnerability type and target type
        cursor.execute("""
            SELECT * FROM findings
            WHERE vulnerability_type = ?
            AND target_type = ?
            AND id != ?
            ORDER BY severity DESC, bounty_amount DESC
            LIMIT ?
        """, (
            finding.vulnerability_type,
            finding.target_type,
            finding.id,
            limit
        ))
        
        rows = cursor.fetchall()
        similar = [self._row_to_finding(row) for row in rows]
        
        # If not enough results, query by vulnerability type only
        if len(similar) < limit:
            cursor.execute("""
                SELECT * FROM findings
                WHERE vulnerability_type = ?
                AND id != ?
                AND id NOT IN ({})
                ORDER BY severity DESC, bounty_amount DESC
                LIMIT ?
            """.format(','.join('?' * len(similar))), 
                (finding.vulnerability_type, finding.id, *[f.id for f in similar], limit - len(similar))
            )
            
            additional_rows = cursor.fetchall()
            similar.extend([self._row_to_finding(row) for row in additional_rows])
        
        logger.debug(f"Found {len(similar)} similar findings for {finding.id}")
        return similar
    
    async def get_exploit_chain(self, cve: str) -> Optional[ExploitChain]:
        """Get exploit chain for a CVE"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT ec.* FROM exploit_chains ec
            JOIN findings f ON f.cve_id = ?
            WHERE ec.vulnerability_types LIKE '%' || f.vulnerability_type || '%'
            ORDER BY ec.success_rate DESC
            LIMIT 1
        """, (cve,))
        
        row = cursor.fetchone()
        if not row:
            return None
        
        return ExploitChain(
            id=row['id'],
            name=row['name'],
            description=row['description'],
            steps=json.loads(row['steps']),
            vulnerability_types=json.loads(row['vulnerability_types']),
            target_types=json.loads(row['target_types']),
            success_rate=row['success_rate'],
            difficulty=row['difficulty'],
            metadata=json.loads(row['metadata']) if row['metadata'] else {},
        )
    
    async def get_all_findings(self, limit: Optional[int] = None) -> List[Finding]:
        """Get all findings"""
        cursor = self.conn.cursor()
        
        if limit:
            cursor.execute("SELECT * FROM findings ORDER BY discovered_at DESC LIMIT ?", (limit,))
        else:
            cursor.execute("SELECT * FROM findings ORDER BY discovered_at DESC")
        
        rows = cursor.fetchall()
        return [self._row_to_finding(row) for row in rows]
    
    async def get_findings_since(self, since: datetime) -> List[Finding]:
        """Get findings since a specific date"""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM findings WHERE discovered_at >= ? ORDER BY discovered_at DESC",
            (since.isoformat(),)
        )
        
        rows = cursor.fetchall()
        return [self._row_to_finding(row) for row in rows]
    
    async def get_findings_by_type(self, target_type: str) -> List[Finding]:
        """Get findings by target type"""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM findings WHERE target_type = ? ORDER BY discovered_at DESC",
            (target_type,)
        )
        
        rows = cursor.fetchall()
        return [self._row_to_finding(row) for row in rows]
    
    async def store_exploit_chain(self, chain: ExploitChain) -> None:
        """Store an exploit chain"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO exploit_chains VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            chain.id,
            chain.name,
            chain.description,
            json.dumps(chain.steps),
            json.dumps(chain.vulnerability_types),
            json.dumps(chain.target_types),
            chain.success_rate,
            chain.difficulty,
            json.dumps(chain.metadata),
            datetime.utcnow().isoformat(),
        ))
        
        self.conn.commit()
        logger.debug(f"Stored exploit chain: {chain.id}")
    
    async def store_pattern_signature(
        self,
        pattern_id: str,
        pattern_type: str,
        signature: str,
        vulnerability_type: str,
        severity: float,
        confidence: float,
        **kwargs
    ) -> None:
        """Store a pattern signature"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO pattern_signatures VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            pattern_id,
            pattern_type,
            signature,
            kwargs.get('description', ''),
            vulnerability_type,
            severity,
            confidence,
            kwargs.get('match_count', 0),
            kwargs.get('success_count', 0),
            kwargs.get('regex_pattern'),
            json.dumps(kwargs.get('keywords', [])),
            json.dumps(kwargs.get('metadata', {})),
        ))
        
        self.conn.commit()
    
    async def update_pattern_stats(self, pattern_id: str, matched: bool, success: bool = False) -> None:
        """Update pattern matching statistics"""
        cursor = self.conn.cursor()
        
        if matched:
            cursor.execute("""
                UPDATE pattern_signatures
                SET match_count = match_count + 1,
                    success_count = success_count + ?
                WHERE id = ?
            """, (1 if success else 0, pattern_id))
            
            self.conn.commit()
    
    async def get_top_patterns(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get top performing patterns"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM pattern_signatures
            WHERE match_count > 0
            ORDER BY success_count DESC, match_count DESC
            LIMIT ?
        """, (limit,))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    async def store_attack_vector(
        self,
        vector_id: str,
        name: str,
        vector_type: str,
        target_type: str,
        vulnerability_type: str,
        **kwargs
    ) -> None:
        """Store an attack vector"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO attack_vectors VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            vector_id,
            name,
            vector_type,
            target_type,
            vulnerability_type,
            kwargs.get('success_count', 0),
            kwargs.get('total_attempts', 0),
            kwargs.get('avg_bounty', 0),
            json.dumps(kwargs.get('templates', [])),
            json.dumps(kwargs.get('prerequisites', [])),
            json.dumps(kwargs.get('metadata', {})),
        ))
        
        self.conn.commit()
    
    async def update_attack_vector_stats(self, vector_id: str, success: bool, bounty: int = 0) -> None:
        """Update attack vector statistics"""
        cursor = self.conn.cursor()
        
        cursor.execute("""
            UPDATE attack_vectors
            SET total_attempts = total_attempts + 1,
                success_count = success_count + ?,
                avg_bounty = (avg_bounty * success_count + ?) / (success_count + ?)
            WHERE id = ?
        """, (1 if success else 0, bounty if success else 0, 1 if success else 0, vector_id))
        
        self.conn.commit()
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Get knowledge base statistics"""
        cursor = self.conn.cursor()
        
        # Total findings
        cursor.execute("SELECT COUNT(*) FROM findings")
        total_findings = cursor.fetchone()[0]
        
        # Validated findings
        cursor.execute("SELECT COUNT(*) FROM findings WHERE validated = 1")
        validated_findings = cursor.fetchone()[0]
        
        # Total bounty
        cursor.execute("SELECT SUM(bounty_amount) FROM findings WHERE bounty_amount IS NOT NULL")
        total_bounty = cursor.fetchone()[0] or 0
        
        # Top vulnerability types
        cursor.execute("""
            SELECT vulnerability_type, COUNT(*) as count
            FROM findings
            WHERE vulnerability_type IS NOT NULL
            GROUP BY vulnerability_type
            ORDER BY count DESC
            LIMIT 5
        """)
        top_vulns = cursor.fetchall()
        
        # Patterns
        cursor.execute("SELECT COUNT(*) FROM pattern_signatures")
        total_patterns = cursor.fetchone()[0]
        
        # Exploit chains
        cursor.execute("SELECT COUNT(*) FROM exploit_chains")
        total_chains = cursor.fetchone()[0]
        
        # Attack vectors
        cursor.execute("SELECT COUNT(*) FROM attack_vectors")
        total_vectors = cursor.fetchone()[0]
        
        return {
            "total_findings": total_findings,
            "validated_findings": validated_findings,
            "total_bounty_earned": total_bounty,
            "top_vulnerabilities": [(row[0], row[1]) for row in top_vulns],
            "total_patterns": total_patterns,
            "total_exploit_chains": total_chains,
            "total_attack_vectors": total_vectors,
        }
    
    def _row_to_finding(self, row: sqlite3.Row) -> Finding:
        """Convert database row to Finding object"""
        return Finding(
            id=row['id'],
            title=row['title'],
            description=row['description'],
            vulnerability_type=row['vulnerability_type'],
            severity=row['severity'],
            target_id=row['target_id'],
            target_name=row['target_name'],
            target_type=row['target_type'],
            code=row['code'],
            url=row['url'],
            proof_of_concept=row['proof_of_concept'],
            impact=row['impact'],
            remediation=row['remediation'],
            status=FindingStatus(row['status']),
            validated=bool(row['validated']),
            bounty_amount=row['bounty_amount'],
            cve_id=row['cve_id'],
            cwe_id=row['cwe_id'],
            discovered_at=datetime.fromisoformat(row['discovered_at']),
            submission_date=datetime.fromisoformat(row['submission_date']) if row['submission_date'] else None,
            tags=json.loads(row['tags']) if row['tags'] else [],
            metadata=json.loads(row['metadata']) if row['metadata'] else {},
        )
