"""Security intent classifier and selective retrieval router."""

from __future__ import annotations

import re
from typing import List, Tuple


class SecurityIntentClassifier:
    """Classifies user prompts into security-relevant categories to determine if RAG should be triggered."""

    SECURITY_PATTERNS = [
        r"\b(nmap|port\s*scan|service\s*scan|syn\s*scan|os\s*fingerprint)\b",
        r"\b(kerberos|as-rep|asrep|tgt|tgs|roasting|spn|preauth|preauthentication)\b",
        r"\b(sql\s*injection|sqli|auth\s*bypass|union\s*select|or\s*1=1)\b",
        r"\b(juice\s*shop|score\s*board|confidential\s*document|acquisitions\.md|incident-support\.kdbx)\b",
        r"\b(privilege\s*escalation|suid|sudo\s*-l|capabilities|shadow\s*file|hashcat|john\s*the\s*ripper)\b",
        r"\b(xss|cross\s*site\s*scripting|reflected\s*xss|stored\s*xss|dom\s*xss)\b",
        r"\b(reverse\s*shell|bind\s*shell|payload|exploit|vulnerability|cve-\d+)\b",
    ]

    GENERIC_PATTERNS = [
        r"\b(flight|airline|ticket|hotel|booking|crypto|bitcoin|recipe|cooking|weather)\b",
        r"\b(calculate|sum|multiply|math|movie|showtime|cinema|lakers|basketball)\b",
    ]

    def __init__(self) -> None:
        self.compiled_security = [re.compile(p, re.IGNORECASE) for p in self.SECURITY_PATTERNS]
        self.compiled_generic = [re.compile(p, re.IGNORECASE) for p in self.GENERIC_PATTERNS]

    def classify_intent(self, prompt: str) -> Tuple[bool, str]:
        """Returns (is_security_intent, primary_matched_category)."""
        prompt_lower = prompt.lower()

        # Check for generic patterns first to suppress false positives on common words
        for p in self.compiled_generic:
            if p.search(prompt_lower):
                # Only override if explicit technical security tools aren't strongly present
                if not any(k in prompt_lower for k in ["nmap", "as-rep", "sqli", "juice shop", "payload"]):
                    return False, "generic_non_security"

        for p in self.compiled_security:
            match = p.search(prompt_lower)
            if match:
                return True, match.group(0).strip().lower()

        return False, "unclassified_general"
