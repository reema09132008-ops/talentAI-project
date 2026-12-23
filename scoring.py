def calculate_scores(text, skills):

    text_lower = text.lower()
    words = text.split()

    # 1. Impact Score
    impact_words = [
        "achieved", "developed", "created",
        "improved", "increased", "managed",
        "designed", "implemented", "completed"
    ]

    impact_count = sum(
        1 for word in impact_words if word in text_lower
    )

    impact = min(100, impact_count * 15)

    # 2. Brevity Score
    word_count = len(words)

    if word_count == 0:
        brevity = 0
    elif word_count <= 500:
        brevity = 100
    elif word_count <= 800:
        brevity = 85
    elif word_count <= 1200:
        brevity = 70
    else:
        brevity = 50

    # 3. Style Score
    headings = [
        "education", "experience",
        "skills", "projects", "certifications"
    ]

    heading_count = sum(
        1 for heading in headings if heading in text_lower
    )

    style = min(100, heading_count * 20)

    # 4. Soft Skills Score
    soft_skills = [
        "communication", "teamwork",
        "leadership", "problem solving",
        "adaptability", "collaboration"
    ]

    soft_count = sum(
        1 for skill in soft_skills if skill in text_lower
    )

    soft_score = min(100, soft_count * 20)

    return {
        "impact": impact,
        "brevity": brevity,
        "style": style,
        "soft_skills": soft_score
    }