# classifier.py

def classify(phq: int, gad: int) -> str:
    """Return overall severity label based on PHQ-9 and GAD-7 scores."""
    total = phq + gad

    if phq >= 20 or gad >= 15:
        return "Critical"
    if phq >= 15 or gad >= 10:
        return "Severe"
    if phq >= 10 or gad >= 7:
        return "Moderate"
    if phq >= 5 or gad >= 5:
        return "Mild"
    return "Minimal"
