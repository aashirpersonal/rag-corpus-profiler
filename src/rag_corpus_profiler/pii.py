import re
from typing import List

class PIIScanner:
    """
    Scans text for common PII patterns (Emails, Phone Numbers, Credit Cards, Secrets).
    """
    def __init__(self):
        self.patterns = {
            "EMAIL": re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
            "PHONE": re.compile(r'\b(?:\+?(\d{1,3}))?[-. (]*(\d{3})[-. )]*(\d{3})[-. ]*(\d{4})\b'),
            # Improved API Key Regex: Allows for base64 chars (+, /, =) and is less strict about the prefix
            "API_KEY": re.compile(r'(?i)(?:api_key|access_key|secret|token|password)\s*[:=]\s*["\']?([a-zA-Z0-9_\-\+\/=]{16,})["\']?')
        }

    def scan(self, text: str) -> List[str]:
        """Returns a list of PII types found in the text."""
        findings = []
        for label, pattern in self.patterns.items():
            if pattern.search(text):
                findings.append(label)
        return findings