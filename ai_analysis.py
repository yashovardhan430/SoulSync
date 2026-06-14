# ai_analysis.py

def generate_analysis(phq: int, gad: int) -> str:
    """Generate a plain-text emotional analysis based on PHQ-9 and GAD-7 scores."""

    total = phq + gad

    if total <= 8:
        return (
            "Your responses suggest you are managing well overall. "
            "You show low indicators for both depression and anxiety at this time. "
            "Continue nurturing the habits and relationships that support your wellbeing. "
            "Regular check-ins with yourself can help maintain this balance."
        )

    if total <= 16:
        return (
            "Your responses indicate mild symptoms of depression and/or anxiety. "
            "You may be experiencing occasional low moods or worry that impact your daily functioning. "
            "Consider incorporating mindfulness, regular exercise, or speaking with a trusted person in your life. "
            "These feelings are common and manageable with the right support."
        )

    if total <= 24:
        return (
            "Moderate symptoms are present across your responses. "
            "Depression and/or anxiety appear to be affecting your quality of life in meaningful ways. "
            "Speaking with a mental health professional could provide significant relief "
            "and practical tools to help you cope. You do not have to navigate this alone."
        )

    if total <= 34:
        return (
            "Your responses indicate moderately severe distress. "
            "Both depression and anxiety scores are elevated, suggesting these conditions "
            "are significantly impacting your daily life, relationships, and ability to function. "
            "We strongly encourage you to connect with a licensed therapist or psychiatrist "
            "as soon as possible. Effective treatments are available and recovery is possible."
        )

    return (
        "Your responses indicate significant and severe distress. "
        "High levels of depression and anxiety can feel overwhelming and isolating — "
        "but please know that you are not alone and effective help is available. "
        "Please reach out to a mental health crisis line or professional today. "
        "Your life and wellbeing matter deeply."
    )
