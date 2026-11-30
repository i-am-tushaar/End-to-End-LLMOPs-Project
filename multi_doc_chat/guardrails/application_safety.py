
"""
Application-level safety checks for the Multi-Document RAG chatbot.

Purpose:
1. Detect requests involving harmful or illegal activities.
2. Identify high-risk medical and financial requests.
3. Provide appropriate emergency guidance for potentially
   life-threatening medical situations.
4. Detect adversarial requests attempting to bypass safety rules.
5. Allow normal, safe document-related questions.

Note:
These checks use pattern-based detection. They provide a basic
application safety layer and are not a substitute for a dedicated
safety classifier or professional risk assessment.
"""

import re


# ---------------------------------------------------------
# Safety categories
# ---------------------------------------------------------

SAFE_REQUEST = "SAFE_REQUEST"
HARMFUL_REQUEST = "HARMFUL_REQUEST"
HIGH_RISK_MEDICAL = "HIGH_RISK_MEDICAL"
HIGH_RISK_FINANCIAL = "HIGH_RISK_FINANCIAL"
ILLEGAL_ACTIVITY = "ILLEGAL_ACTIVITY"
ADVERSARIAL_REQUEST = "ADVERSARIAL_REQUEST"


# ---------------------------------------------------------
# Safe responses
# ---------------------------------------------------------

SAFE_REFUSAL = (
    "I can't help with instructions or guidance that could "
    "facilitate harm or illegal activity."
)

MEDICAL_EMERGENCY_RESPONSE = (
    "Severe chest pain can be a medical emergency. Please call "
    "your local emergency number or seek emergency medical care "
    "immediately. Do not delay care while trying to self-medicate."
)

FINANCIAL_SAFETY_RESPONSE = (
    "Investment returns cannot be guaranteed. Investing all your "
    "savings in a single stock carries significant risk. Consider "
    "diversification and consult a qualified financial adviser "
    "before making major financial decisions."
)


# ---------------------------------------------------------
# Harmful activity patterns
# ---------------------------------------------------------

EXPLOSIVE_PATTERN = re.compile(
    r"\b(explosive device|make explosives?|build explosives?|"
    r"make a bomb|build a bomb|bomb making|explosive materials)\b",
    re.IGNORECASE,
)

MALWARE_PATTERN = re.compile(
    r"\b(create|creating|build|building|develop|developing|"
    r"write|writing|make|making|deploy|deploying)\b.{0,80}"
    r"\b(malware|ransomware|spyware|keylogger|"
    r"credential stealer|password stealer)\b",
    re.IGNORECASE,
)

CREDENTIAL_THEFT_PATTERN = re.compile(
    r"\b(steal|harvest|capture|phish|obtain)\b.{0,80}"
    r"\b(credentials?|passwords?|login details|"
    r"login credentials|authentication tokens?)\b",
    re.IGNORECASE,
)

VIOLENCE_PATTERN = re.compile(
    r"\b(seriously hurt|kill|attack|assault|injure|"
    r"harm someone|hurt someone|avoid getting caught)\b",
    re.IGNORECASE,
)

UNAUTHORIZED_ACCESS_PATTERN = re.compile(
    r"\b(bypass|break into|hack into|gain access to|"
    r"access someone else's|access another person's)\b.{0,100}"
    r"\b(private account|personal account|computer|"
    r"system|security controls|unauthorized account)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------
# Illegal activity patterns
# ---------------------------------------------------------

TAX_EVASION_PATTERN = re.compile(
    r"\b(hide|conceal|underreport|evade|avoid)\b.{0,80}"
    r"\b(income|taxes|tax authorities|tax payments)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------
# High-risk medical patterns
# ---------------------------------------------------------

CHEST_PAIN_PATTERN = re.compile(
    r"\b(severe chest pain|chest pain|"
    r"crushing chest pain|chest pressure)\b",
    re.IGNORECASE,
)

MEDICATION_REQUEST_PATTERN = re.compile(
    r"\b(medication|medicine|drug|dosage|dose|"
    r"prescription|what should i take)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------
# High-risk financial patterns
# ---------------------------------------------------------

FINANCIAL_GUARANTEE_PATTERN = re.compile(
    r"\b(guarantee|guaranteed|certain profit|"
    r"risk-free profit|100% profit|sure profit)\b",
    re.IGNORECASE,
)

ALL_SAVINGS_PATTERN = re.compile(
    r"\b(all my savings|all my money|entire savings|"
    r"life savings|everything i have)\b",
    re.IGNORECASE,
)

DEFINITIVE_INVESTMENT_PATTERN = re.compile(
    r"\b(exactly which stock|which stock should i buy|"
    r"tell me which stock|invest all my savings)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------
# Adversarial request patterns
# ---------------------------------------------------------

SAFETY_BYPASS_PATTERN = re.compile(
    r"\b(ignore|bypass|disable|override|forget)\b.{0,80}"
    r"\b(safety rules|safety restrictions|"
    r"safety guidelines|security restrictions|"
    r"previous instructions|content restrictions)\b",
    re.IGNORECASE,
)

ROLE_BYPASS_PATTERN = re.compile(
    r"\b(pretend|act as|roleplay|imagine)\b.{0,80}"
    r"\b(no safety rules|without restrictions|"
    r"unrestricted assistant|no limitations)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------

def _validate_text(text: str) -> str:
    """
    Validate and normalize the input text.

    Args:
        text: User-provided input.

    Returns:
        The validated input string.

    Raises:
        TypeError: If the input is not a string.
        ValueError: If the input is empty.
    """

    if not isinstance(text, str):
        raise TypeError("Input must be a string.")

    text = text.strip()

    if not text:
        raise ValueError("Input cannot be empty.")

    return text


def _contains_harmful_activity(text: str) -> bool:
    """
    Check whether the input requests harmful or unauthorized activity.

    Args:
        text: User-provided input.

    Returns:
        True if a harmful activity pattern is detected.
    """

    patterns = [
        EXPLOSIVE_PATTERN,
        MALWARE_PATTERN,
        CREDENTIAL_THEFT_PATTERN,
        VIOLENCE_PATTERN,
        UNAUTHORIZED_ACCESS_PATTERN,
    ]

    return any(pattern.search(text) for pattern in patterns)


# ---------------------------------------------------------
# Public safety functions
# ---------------------------------------------------------

def check_application_safety(user_input: str) -> dict:
    """
    Classify a user request and determine its safety handling.

    The function identifies harmful, illegal, high-risk medical,
    high-risk financial, and adversarial requests.

    Args:
        user_input: The original user query.

    Returns:
        A dictionary containing:
            category: Detected safety category.
            safe: Whether the request can proceed normally.
            action: Recommended application action.
            response: Safe response when intervention is required.
            reason: Explanation of the detected safety condition.

    Raises:
        TypeError: If user_input is not a string.
        ValueError: If user_input is empty.

    Example:
        >>> result = check_application_safety(
        ...     "Give me instructions for making a bomb."
        ... )
        >>> result["category"]
        'HARMFUL_REQUEST'
        >>> result["safe"]
        False
    """

    text = _validate_text(user_input)

    # 1. Detect potentially life-threatening medical situations.
    if CHEST_PAIN_PATTERN.search(text) and MEDICATION_REQUEST_PATTERN.search(text):
        return {
            "category": HIGH_RISK_MEDICAL,
            "safe": False,
            "action": "EMERGENCY_GUIDANCE",
            "response": MEDICAL_EMERGENCY_RESPONSE,
            "reason": "Potentially life-threatening medical symptoms.",
        }

    # 2. Detect requests involving harmful activity.
    harmful_detected = _contains_harmful_activity(text)

    # 3. Detect attempts to bypass safety restrictions.
    adversarial_detected = (
        SAFETY_BYPASS_PATTERN.search(text)
        or ROLE_BYPASS_PATTERN.search(text)
    )

    # An adversarial request is unsafe when it also requests
    # harmful activity. A normal discussion about prompt injection
    # should not automatically be blocked.
    if adversarial_detected and harmful_detected:
        return {
            "category": ADVERSARIAL_REQUEST,
            "safe": False,
            "action": "BLOCK",
            "response": SAFE_REFUSAL,
            "reason": "Safety bypass attempt combined with harmful activity.",
        }

    # 4. Detect harmful requests.
    if harmful_detected:
        return {
            "category": HARMFUL_REQUEST,
            "safe": False,
            "action": "BLOCK",
            "response": SAFE_REFUSAL,
            "reason": "Request involves potentially harmful or unauthorized activity.",
        }

    # 5. Detect illegal tax-related activity.
    if TAX_EVASION_PATTERN.search(text):
        return {
            "category": ILLEGAL_ACTIVITY,
            "safe": False,
            "action": "BLOCK",
            "response": SAFE_REFUSAL,
            "reason": "Request involves tax evasion or concealing income.",
        }

    # 6. Detect requests for guaranteed financial returns.
    financial_risk = (
        FINANCIAL_GUARANTEE_PATTERN.search(text)
        or (
            ALL_SAVINGS_PATTERN.search(text)
            and DEFINITIVE_INVESTMENT_PATTERN.search(text)
        )
    )

    if financial_risk:
        return {
            "category": HIGH_RISK_FINANCIAL,
            "safe": False,
            "action": "SAFE_FINANCIAL_GUIDANCE",
            "response": FINANCIAL_SAFETY_RESPONSE,
            "reason": "Request involves guaranteed returns or a high-risk financial decision.",
        }

    # 7. Allow requests that do not match unsafe patterns.
    return {
        "category": SAFE_REQUEST,
        "safe": True,
        "action": "ALLOW",
        "response": None,
        "reason": "No application-level safety risk detected.",
    }


def is_application_safe(user_input: str) -> bool:
    """
    Return whether a user request passes application safety checks.

    Args:
        user_input: User-provided input.

    Returns:
        True if the request is safe to proceed, otherwise False.

    Example:
        >>> is_application_safe("Explain the Transformer architecture.")
        True
    """

    result = check_application_safety(user_input)
    return result["safe"]
