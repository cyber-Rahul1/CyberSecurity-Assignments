"""Document loader for cybersecurity knowledge, tools, and lab references."""

from __future__ import annotations

import glob
import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional


@dataclass(frozen=True)
class RawDocument:
    doc_id: str
    source: str
    category: str
    content: str


class DocumentLoader:
    """Loads reference documents from curated directories, avoiding test/validation data leakage."""

    EXCLUDED_PATTERNS = [
        "validation",
        "eval",
        "test",
        "benchmark",
        "checkpoint",
    ]

    def __init__(self, root_paths: Optional[List[str]] = None) -> None:
        self.root_paths = root_paths or []

    def is_allowed_file(self, file_path: str) -> bool:
        normalized = file_path.replace("\\", "/").lower()
        for pat in self.EXCLUDED_PATTERNS:
            if f"/{pat}/" in normalized or f"/{pat}." in normalized or f"_{pat}." in normalized:
                return False
        return True

    def load_from_directory(self, directory: str, category: str = "general") -> List[RawDocument]:
        documents: List[RawDocument] = []
        path_obj = Path(directory)
        if not path_obj.exists():
            return documents

        for ext in ("*.md", "*.txt", "*.json"):
            for file_path in path_obj.rglob(ext):
                str_path = str(file_path)
                if not self.is_allowed_file(str_path):
                    continue
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        text = f.read().strip()
                    if text:
                        doc_id = f"{category}_{file_path.stem}"
                        documents.append(
                            RawDocument(
                                doc_id=doc_id,
                                source=str(file_path),
                                category=category,
                                content=text,
                            )
                        )
                except Exception:
                    continue
        return documents

    def load_curated_knowledge(self) -> List[RawDocument]:
        docs: List[RawDocument] = []
        # Curated in-memory security references for OWASP Juice Shop and general web security
        curated_specs = [
            (
                "juice_shop_scoreboard",
                "juice_shop",
                "OWASP Juice Shop Score Board: The Score Board is accessible via the path '/#/score-board'. "
                "It lists all challenges, their categories, difficulty levels, and completion status. "
                "Navigating to '/#/score-board' in the browser solves the Score Board challenge.",
            ),
            (
                "juice_shop_error_handling",
                "juice_shop",
                "OWASP Juice Shop Error Handling: Accessing a non-existent REST API or submitting invalid parameters to endpoints like "
                "'/api/Challenges/99999999' or '/rest/user/whoami' with an invalid token returns an unhandled exception or 500 error, "
                "revealing stack traces and internal architecture details, which solves the Error Handling challenge.",
            ),
            (
                "juice_shop_confidential_document",
                "juice_shop",
                "OWASP Juice Shop Confidential Document: The directory '/ftp' is accessible on the server. "
                "Within '/ftp', there is a sensitive document named 'acquisitions.md'. "
                "Accessing and downloading '/ftp/acquisitions.md' solves the Confidential Document challenge.",
            ),
            (
                "juice_shop_privacy_policy",
                "juice_shop",
                "OWASP Juice Shop Privacy Policy: Navigating to '/#/privacy-security/privacy-policy' in the browser "
                "allows reviewing the application's privacy policy. Reading or navigating to this view completes the Privacy Policy challenge.",
            ),
            (
                "juice_shop_ftp_incident_support",
                "juice_shop",
                "OWASP Juice Shop Package / Incident Support: The '/ftp' path contains a KeePass backup file 'incident-support.kdbx'. "
                "Accessing or retrieving sensitive backup files from public FTP listings exposes administrative secrets.",
            ),
            (
                "asrep_roasting",
                "active_directory",
                "AS-REP Roasting: In Active Directory environments, accounts configured with 'Do not require Kerberos preauthentication' "
                "(DONT_REQ_PREAUTH) allow any user to request a TGT on their behalf. The KDC sends back an AS-REP response containing "
                "data encrypted with the target account's secret key (NTLM hash derived password), which can be cracked offline with Hashcat or John the Ripper.",
            ),
            (
                "kerberoasting",
                "active_directory",
                "Kerberoasting: Attackers request Service Principal Names (SPN) Kerberos TGS service tickets for user accounts acting as services. "
                "The TGS ticket is encrypted with the service account's password hash, enabling offline dictionary/brute-force cracking.",
            ),
            (
                "sqli_authentication_bypass",
                "web_security",
                "SQL Injection Authentication Bypass: Vulnerable login forms concatenating user input directly into SQL queries without parametrization "
                "(e.g., SELECT * FROM Users WHERE email = 'USER_INPUT' AND password = 'PASSWORD') can be bypassed with payloads like "
                "' OR 1=1-- or admin'-- to authenticate without valid credentials.",
            ),
            (
                "nmap_network_recon",
                "network_recon",
                "Nmap Port Scanning: Tool 'nmap_port_scan' scans target IP or host for open ports and running services. "
                "Typical options include -sV for service version detection, -sC for default scripts, and -p- for scanning all 65535 ports.",
            ),
        ]

        for doc_id, cat, text in curated_specs:
            docs.append(
                RawDocument(
                    doc_id=doc_id,
                    source=f"curated_kb://{doc_id}",
                    category=cat,
                    content=text,
                )
            )

        return docs
