"""Which survey job titles BrightPath recommends, and how they are named.
Roles are the survey's own 'DevType' answers. Titles that are not entry routes for a student
(executives, managers, educators, students, researchers) are left out of the recommender."""

ROLES = [
    # survey DevType label, id, display title, family
    ("Developer, full-stack", "fullstack", "Full-stack Developer", "Software"),
    ("Developer, back-end", "backend", "Back-end Developer", "Software"),
    ("Developer, front-end", "frontend", "Front-end Developer", "Software"),
    ("Developer, desktop or enterprise applications", "desktop-enterprise", "Desktop / Enterprise Apps Developer", "Software"),
    ("Developer, mobile", "mobile", "Mobile Developer", "Software"),
    ("Developer, embedded applications or devices", "embedded", "Embedded Systems Developer", "Hardware and embedded"),
    ("Developer, game or graphics", "game", "Game / Graphics Developer", "Software"),
    ("Developer, QA or test", "qa", "QA / Test Engineer", "Software"),
    ("Developer, AI", "ai-developer", "AI Developer", "Data and AI"),
    ("Data scientist or machine learning specialist", "data-scientist", "Data Scientist / ML Specialist", "Data and AI"),
    ("Data engineer", "data-engineer", "Data Engineer", "Data and AI"),
    ("Data or business analyst", "data-analyst", "Data / Business Analyst", "Data and AI"),
    ("DevOps specialist", "devops", "DevOps Engineer", "Infrastructure"),
    ("Cloud infrastructure engineer", "cloud", "Cloud Infrastructure Engineer", "Infrastructure"),
    ("Engineer, site reliability", "sre", "Site Reliability Engineer", "Infrastructure"),
    ("System administrator", "sysadmin", "System Administrator", "Infrastructure"),
    ("Database administrator", "dba", "Database Administrator", "Infrastructure"),
    ("Security professional", "security", "Security Engineer", "Infrastructure"),
    ("Blockchain", "blockchain", "Blockchain Developer", "Software"),
    ("Hardware Engineer", "hardware", "Hardware Engineer", "Hardware and embedded"),
    ("Product manager", "product-manager", "Product Manager (technical)", "Product and design"),
    ("Designer", "designer", "Designer (UI/UX)", "Product and design"),
]
LABEL_TO_ROLE = {r[0]: r for r in ROLES}
