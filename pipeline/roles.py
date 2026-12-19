"""Roles BrightPath recommends, with the survey answer that names each role in each year.
Roles are the survey's own job titles ("best describes your current role"). Titles that are not entry
routes for a student (executives, managers, architects, educators, students, researchers) are left out."""

ROLES = [
    # id, display title, family, {year: survey label}
    ("fullstack", "Full-stack Developer", "Software", {"2024": "Developer, full-stack", "2026": "Developer, full-stack"}),
    ("backend", "Back-end Developer", "Software", {"2024": "Developer, back-end", "2026": "Developer, back-end"}),
    ("frontend", "Front-end Developer", "Software", {"2024": "Developer, front-end", "2026": "Developer, front-end"}),
    ("software-engineer", "Software Engineer (generalist)", "Software", {"2026": "Software engineer"}),
    ("desktop-enterprise", "Desktop / Enterprise Apps Developer", "Software", {"2024": "Developer, desktop or enterprise applications", "2026": "Developer, desktop or enterprise applications"}),
    ("mobile", "Mobile Developer", "Software", {"2024": "Developer, mobile", "2026": "Developer, mobile"}),
    ("embedded", "Embedded Systems Developer", "Hardware and embedded", {"2024": "Developer, embedded applications or devices", "2026": "Developer, embedded applications or devices"}),
    ("game", "Game / Graphics Developer", "Software", {"2024": "Developer, game or graphics", "2026": "Developer, game or graphics"}),
    ("qa", "QA / Test Engineer", "Software", {"2024": "Developer, QA or test", "2026": "Developer, QA or test"}),
    ("ai-developer", "AI Application Developer", "Data and AI", {"2024": "Developer, AI", "2026": "Developer, AI apps or physical AI"}),
    ("ml-engineer", "AI / ML Engineer", "Data and AI", {"2026": "AI/ML engineer"}),
    ("data-scientist", "Data Scientist", "Data and AI", {"2024": "Data scientist or machine learning specialist", "2026": "Data scientist"}),
    ("data-engineer", "Data Engineer", "Data and AI", {"2024": "Data engineer", "2026": "Data engineer"}),
    ("data-analyst", "Data / Business Analyst", "Data and AI", {"2024": "Data or business analyst", "2026": "Data or business analyst"}),
    ("devops", "DevOps Engineer", "Infrastructure", {"2024": "DevOps specialist", "2026": "DevOps engineer or professional"}),
    ("cloud", "Cloud Infrastructure Engineer", "Infrastructure", {"2024": "Cloud infrastructure engineer", "2026": "Cloud infrastructure engineer"}),
    ("sre", "Site Reliability Engineer", "Infrastructure", {"2024": "Engineer, site reliability", "2026": "Site reliability engineer"}),
    ("sysadmin", "System Administrator", "Infrastructure", {"2024": "System administrator", "2026": "System administrator"}),
    ("support", "Support Engineer / IT Support", "Infrastructure", {"2026": "Support engineer or analyst"}),
    ("dba", "Database Administrator", "Infrastructure", {"2024": "Database administrator", "2026": "Database administrator or engineer"}),
    ("security", "Security Engineer", "Infrastructure", {"2024": "Security professional", "2026": "Cybersecurity or InfoSec professional"}),
    ("solutions-engineer", "Solutions / Implementation Engineer", "Product and design", {"2026": "Solutions engineer, implementation engineer, or forward-deployed engineer"}),
    ("blockchain", "Blockchain Developer", "Software", {"2024": "Blockchain"}),
    ("hardware", "Hardware Engineer", "Hardware and embedded", {"2024": "Hardware Engineer", "2026": "Hardware engineer"}),
    ("product-manager", "Product Manager (technical)", "Product and design", {"2024": "Product manager", "2026": "Product manager"}),
    ("designer", "Designer (UI/UX)", "Product and design", {"2024": "Designer", "2026": "UX, research, or UI design professional"}),
]

def label_map(year):
    return {labels[year]: rid for rid, _, _, labels in ROLES if year in labels}
