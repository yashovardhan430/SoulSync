# resources.py

def get_resources(severity: str) -> str:
    """Return recommended support resources based on severity."""

    base = (
        "• Practice mindfulness meditation for 10 minutes daily\n"
        "• Maintain a consistent sleep schedule of 7–9 hours\n"
        "• Engage in at least 30 minutes of physical activity daily\n"
        "• Limit alcohol and caffeine intake\n"
        "• Journaling: write 3 things you are grateful for each day"
    )

    mild = (
        "\n• Consider speaking with a licensed therapist or counselor\n"
        "• Try deep breathing exercises (4-7-8 technique)\n"
        "• Connect with supportive friends or family members"
    )

    moderate = (
        "\n• Seek professional mental health support soon\n"
        "• iCall (India): 9152987821 — free counseling\n"
        "• Vandrevala Foundation: 1860-2662-345 (24/7)\n"
        "• Consider cognitive behavioral therapy (CBT)"
    )

    severe = (
        "\n• Please reach out to a mental health professional immediately\n"
        "• iCall Crisis Support: 9152987821\n"
        "• Vandrevala Foundation: 1860-2662-345 (24/7)\n"
        "• NIMHANS Helpline: 080-46110007\n"
        "• Consider a same-week appointment with a psychiatrist"
    )

    if severity in ("Critical", "Severe"):
        return base + mild + moderate + severe
    if severity == "Moderate":
        return base + mild + moderate
    if severity == "Mild":
        return base + mild
    return base
