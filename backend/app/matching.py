from app.db import Job
from app.schemas import Profile

SKILLS = (
    "Python", "SQL", "Git", "Figma", "UI Design", "Prototyping", "Excel", "React",
    "TypeScript", "JavaScript", "CSS", "Linux", "Docker", "Research", "Writing",
    "Java", "Kubernetes", "AWS", "HTML", "Pandas", "Communication", "Tableau",
)


def compatibility(job: Job, profile: Profile) -> dict:
    user_skills = {skill.casefold() for skill in profile.skills}
    matched = [skill for skill in job.skills if skill.casefold() in user_skills]
    missing = [skill for skill in job.skills if skill.casefold() not in user_skills]
    reasons = []
    points = available = 0
    if user_skills and job.skills:
        available += 60
        points += round(60 * len(matched) / len(job.skills))
        reasons.append(f"{len(matched)} of {len(job.skills)} listed skills match")
    if profile.locations:
        available += 25
        if any(place.casefold() in job.location.casefold() for place in profile.locations):
            points += 25
            reasons.append("Preferred location")
    if profile.interests:
        available += 15
        if job.kind in profile.interests:
            points += 15
            reasons.append("Preferred employment type")
    return {
        "score": round(100 * points / available) if available else None,
        "reasons": reasons,
        "matched": matched,
        "missing": missing,
    }


def meets_pay(job: Job, profile: Profile) -> bool:
    threshold = profile.stipend if job.kind == "Internship" else profile.annual_ctc
    period = "month" if job.kind == "Internship" else "year"
    return not threshold or (
        job.salary is not None and job.currency == "INR" and job.period == period
        and job.salary >= threshold
    )
