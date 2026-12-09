from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.db import Job

ROWS = [
    ("Associate Software Engineer", "Atlas Labs", "AL", "Bengaluru", "Hybrid", "Full-time", ["Python", "SQL", "Git"]),
    ("Product Design Intern", "Forma Studio", "FS", "Remote", "Remote", "Internship", ["Figma", "UI Design", "Prototyping"]),
    ("Junior Data Analyst", "Northstar Analytics", "NA", "Hyderabad", "On-site", "Full-time", ["SQL", "Excel", "Python"]),
    ("Frontend Developer Intern", "Pixelcraft", "PX", "Pune", "Hybrid", "Internship", ["React", "TypeScript", "CSS"]),
    ("Graduate Platform Engineer", "Meridian Systems", "MS", "Chennai", "On-site", "Full-time", ["Linux", "Python", "Docker"]),
    ("Research Operations Intern", "Juniper Works", "JW", "Remote", "Remote", "Internship", ["Research", "Excel", "Writing"]),
]


def seed(db: Session) -> None:
    for index, (title, company, _, location, mode, kind, skills) in enumerate(ROWS):
        key = f"demo-{index}"
        if db.get(Job, key):
            continue
        db.add(Job(
            id=key, title=title, company=company, location=location, mode=mode,
            kind=kind, source="Development fixture", url="", posted=None,
            verified=datetime.now(UTC).isoformat(), demo=True, skills=skills,
            eligibility="Sample role for students or recent graduates",
            description=f"Explore a sample {title.lower()} role. Practice reviewing requirements, identifying relevant skills and preparing application materials.",
        ))
    db.commit()
