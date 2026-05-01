import re
import os


# ---------------- BASIC CLEANING ----------------

def clean_text(text):
    return re.sub(r"\s+", " ", text.lower()).strip()


def normalize_text(text):
    return re.sub(r"\s+", " ", text).strip()


# ---------------- NAME + REGISTER NUMBER ----------------

def extract_register_number_from_filename(filename):
    name = os.path.splitext(filename)[0].upper()

    # Handles:
    # MANASA - RA2411028010049
    # MANASA_RA2411028010049
    # MANASA RA2411028010049
    # MANASA-RA2411028010049
    # MANASA (RA2411028010049)
    match = re.search(r"RA\d{13}", name)

    if match:
        return match.group(0)

    return None


def extract_name_from_filename(filename):
    name = os.path.splitext(filename)[0]

    # Remove register number
    name = re.sub(r"RA\d{13}", "", name, flags=re.I)

    # Clean separators
    name = name.replace("_", " ").replace("-", " ")
    name = re.sub(r"[(){}\[\]]", " ", name)
    name = re.sub(r"\s+", " ", name).strip()

    if name:
        return name.title()

    return "Name Not Found"


def extract_name(text, filename):
    filename_name = extract_name_from_filename(filename)

    if filename_name != "Name Not Found":
        return filename_name

    normalized = normalize_text(text)

    patterns = [
        r"full\s*name\s*[:\-]?\s*([A-Z][A-Za-z\s.]{2,60})",
        r"name\s*[:\-]?\s*([A-Z][A-Za-z\s.]{2,60})"
    ]

    for pattern in patterns:
        match = re.search(pattern, normalized, re.I)
        if match:
            name = match.group(1).strip()
            name = re.split(
                r"\b(gender|date|dob|department|specialization|email|mail|mobile|phone)\b",
                name,
                flags=re.I
            )[0].strip()
            if name:
                return name.title()

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    bad_words = [
        "resume", "curriculum", "vitae", "email", "phone",
        "linkedin", "github", "portfolio", "objective",
        "personal information", "academic details"
    ]

    for line in lines[:12]:
        lower = line.lower()
        if any(word in lower for word in bad_words):
            continue
        if re.search(r"\d|@|http|www", line):
            continue
        if 2 <= len(line.split()) <= 5:
            return line.title()

    return filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").title()


def extract_register_number(text, filename):
    reg_from_file = extract_register_number_from_filename(filename)

    if reg_from_file:
        return reg_from_file

    patterns = [
        r"\bRA\d{13}\b",
        r"reg(?:ister)?\.?\s*(?:no|number)?\s*[:\-]?\s*(RA\d{13})",
        r"roll\s*(?:no|number)?\s*[:\-]?\s*(RA\d{13})"
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return match.group(1).upper() if match.groups() else match.group(0).upper()

    return "Not Found"


# ---------------- NUMERIC EXTRACTION ----------------

def find_number_near_keywords(text, keywords, min_value=0, max_value=100):
    """
    Extracts numbers from table-style or normal resume text.

    Examples handled:
    10th Percentage (2 decimal places) 88.60%
    Class X 92%
    Secondary School Percentage - 86.5
    12th Percentage / Diploma Percentage 83.60%
    SRMIST CGPA (Up to 3rd Semester) 9.21
    CGPA: 9.81
    """

    normalized = normalize_text(text)

    for keyword in keywords:
        pattern = rf"{keyword}[^0-9]{{0,160}}(\d{{1,3}}(?:\.\d+)?)"
        match = re.search(pattern, normalized, re.I)

        if match:
            try:
                value = float(match.group(1))
                if min_value <= value <= max_value:
                    return value
            except ValueError:
                pass

    return None


def find_10th_percentage(text):
    return find_number_near_keywords(
        text,
        [
            r"10th\s*percentage",
            r"10\s*percentage",
            r"class\s*10",
            r"class\s*x",
            r"x\s*percentage",
            r"secondary\s*school",
            r"secondary",
            r"ssc",
            r"cbse\s*10",
            r"icse\s*10",
            r"10th\s*marks",
            r"10th\s*grade"
        ],
        0,
        100
    )


def find_12th_percentage(text):
    return find_number_near_keywords(
        text,
        [
            r"12th\s*percentage",
            r"12\s*percentage",
            r"class\s*12",
            r"class\s*xii",
            r"xii\s*percentage",
            r"higher\s*secondary",
            r"hsc",
            r"senior\s*secondary",
            r"diploma\s*percentage",
            r"12th\s*marks",
            r"12th\s*grade"
        ],
        0,
        100
    )


def find_cgpa(text):
    return find_number_near_keywords(
        text,
        [
            r"srmist\s*cgpa",
            r"current\s*cgpa",
            r"overall\s*cgpa",
            r"cgpa",
            r"gpa"
        ],
        0,
        10
    )


# ---------------- MARK SCORING ----------------

def academic_percentage_score(value):
    if value is None:
        return 0
    if value >= 96:
        return 2.5
    if value >= 91:
        return 2
    if value >= 86:
        return 1.5
    if value >= 75:
        return 1
    return 0.5


def cgpa_score(value):
    if value is None:
        return 0
    if value > 9.5:
        return 5
    if value >= 9.1:
        return 4
    if value >= 8.6:
        return 3
    if value >= 7.5:
        return 2
    return 1


# ---------------- CATEGORY SCORING ----------------

def score_github(lower):
    marks = 0
    strong = []
    missing = []
    suggestions = []

    if "github" not in lower:
        missing.append("GitHub profile missing")
        suggestions.append("Add GitHub link and mention repositories/contributions")
        return marks, strong, missing, suggestions

    strong.append("GitHub profile mentioned")

    repo_match = re.search(
        r"(\d+)\s*(repositories|repository|repos|repo)",
        lower
    )

    if repo_match:
        repos = int(repo_match.group(1))

        if repos > 20:
            marks += 5
        elif repos >= 16:
            marks += 4
        elif repos >= 11:
            marks += 3
        elif repos >= 6:
            marks += 2
        elif repos >= 1:
            marks += 1

        strong.append(f"GitHub repositories found: {repos}")
    else:
        missing.append("GitHub repository count missing")
        suggestions.append("Mention number of GitHub repositories")

    if "monthly" in lower or "per month" in lower or "contribution frequency" in lower:
        marks += 2
        strong.append("GitHub contribution frequency found")
    else:
        missing.append("Monthly GitHub contribution frequency missing")

    if "community project" in lower or "open source" in lower or "community" in lower:
        marks += 3
        strong.append("Community/open-source project found")
    else:
        missing.append("Community project details missing")

    if "collaboration" in lower or "collaborated" in lower or "team project" in lower:
        marks += 5
        strong.append("Collaboration details found")
    else:
        missing.append("GitHub collaboration details missing")

    return min(marks, 15), strong, missing, suggestions


def score_coding_platform(lower):
    marks = 0
    strong = []
    missing = []
    suggestions = []

    platforms = [
        "leetcode", "hackerrank", "codechef",
        "geeksforgeeks", "gfg", "codeforces"
    ]

    if not any(platform in lower for platform in platforms):
        missing.append("Coding platform details missing")
        suggestions.append("Add LeetCode/HackerRank/CodeChef profile with badges and solved count")
        return marks, strong, missing, suggestions

    strong.append("Coding platform profile found")

    badge_match = re.search(
        r"(\d+)\s*(badges|badge|stars|star|recognitions|recognition)",
        lower
    )

    if badge_match:
        badges = int(badge_match.group(1))

        if badges >= 5:
            marks += 5
        elif badges == 4:
            marks += 4
        elif badges == 3:
            marks += 3
        elif badges == 2:
            marks += 2
        elif badges == 1:
            marks += 1

        strong.append(f"Coding badges/recognitions found: {badges}")
    else:
        missing.append("Coding badges/recognitions missing")

    solved_match = re.search(
        r"(\d+)\s*(medium|difficult|hard|problems|questions)",
        lower
    )

    if solved_match:
        solved = int(solved_match.group(1))

        if solved > 20:
            marks += 5
        elif solved >= 16:
            marks += 4
        elif solved >= 11:
            marks += 3
        elif solved >= 6:
            marks += 2
        elif solved >= 1:
            marks += 1

        strong.append(f"Coding questions/problems found: {solved}")
    else:
        missing.append("Medium/difficult questions solved count missing")
        suggestions.append("Mention number of medium/difficult coding questions solved")

    return min(marks, 10), strong, missing, suggestions


def score_internship(lower):
    marks = 0
    strong = []
    missing = []
    suggestions = []

    has_internship = (
        "internship" in lower or
        "intern" in lower or
        "industrial training" in lower or
        "training" in lower
    )

    if not has_internship:
        missing.append("Internship missing")
        suggestions.append("Add internship details with company name and duration")
        return marks, strong, missing, suggestions

    strong.append("Internship experience found")

    if "iit" in lower or "nit" in lower:
        marks = max(marks, 5)
    elif "srm placement" in lower or "placement process" in lower:
        marks = max(marks, 5)
    elif "fortune 500" in lower:
        marks = max(marks, 4)
    elif "company" in lower or "startup" in lower or "industrial training" in lower:
        marks = max(marks, 3)
    else:
        marks = max(marks, 2)

    if (
        "3 months" in lower or
        "three months" in lower or
        "4 months" in lower or
        "5 months" in lower or
        "6 months" in lower
    ):
        marks = max(marks, 5)
        strong.append("Internship duration is 3 months or more")
    elif (
        "28 days" in lower or
        "4-week" in lower or
        "4 week" in lower or
        "1 month" in lower or
        "2 months" in lower
    ):
        marks = max(marks, 2)
        missing.append("Internship duration is less than 3 months")
        suggestions.append("Add internship of minimum 3 months for better score")

    if "paid" in lower:
        marks += 1
        strong.append("Paid internship found")

    return min(marks, 10), strong, missing, suggestions


def score_certifications(lower):
    marks = 0
    strong = []
    missing = []
    suggestions = []

    cert_keywords = {
        "cisco": 5,
        "ccna": 5,
        "ccnp": 5,
        "mcna": 5,
        "mcnp": 5,
        "matlab": 5,
        "redhat": 5,
        "ibm": 5,
        "nptel": 3,
        "coursera": 2,
        "aws": 5,
        "azure": 5,
        "java": 1,
        "python": 1,
        "c++": 1,
        "c programming": 1,
        "udemy": 0.5
    }

    found = []

    for key, value in cert_keywords.items():
        if key in lower:
            marks += value
            found.append(key.upper())

    if found:
        strong.append("Certifications found: " + ", ".join(found[:5]))
    else:
        missing.append("Certifications missing")
        suggestions.append("Add certifications like NPTEL, Cisco, AWS, Azure, Coursera")

    return min(marks, 15), strong, missing, suggestions


def score_projects(lower):
    strong = []
    missing = []
    suggestions = []

    if "project" not in lower and "projects" not in lower:
        missing.append("Projects missing")
        suggestions.append("Add at least 2 to 3 good academic/technical projects")
        return 0, strong, missing, suggestions

    strong.append("Projects found")

    if "iit" in lower or "nit" in lower or "drdo" in lower:
        return 5, strong, missing, suggestions

    if "government" in lower:
        return 4, strong, missing, suggestions

    if (
        "web application" in lower or
        "mobile application" in lower or
        "android" in lower or
        "react" in lower or
        "flask" in lower or
        "node" in lower
    ):
        return 3, strong, missing, suggestions

    return 2, strong, missing, suggestions


def score_fsd(lower):
    fsd_words = [
        "full stack", "react", "node", "express",
        "mysql", "mongodb", "backend", "frontend",
        "flask", "django", "api"
    ]

    count = sum(1 for word in fsd_words if word in lower)

    if count >= 3:
        return 5, ["Full-stack development experience found"], [], []

    return (
        0,
        [],
        ["Full-stack project not clear"],
        ["Mention one full-stack project with frontend, backend and database"]
    )


def score_hackathon(lower):
    strong = []
    missing = []
    suggestions = []

    if "hackathon" not in lower and "coding competition" not in lower:
        missing.append("Hackathon participation missing")
        suggestions.append("Add hackathons or coding competitions participated/won")
        return 0, strong, missing, suggestions

    strong.append("Hackathon/coding competition found")

    if "first prize" in lower or "winner" in lower:
        return 5, strong, missing, suggestions

    if "second prize" in lower or "runner" in lower:
        return 4, strong, missing, suggestions

    if "third prize" in lower or "finals" in lower:
        return 3, strong, missing, suggestions

    return 2, strong, missing, suggestions


def score_inhouse(lower):
    if (
        "faculty" in lower or
        "srmist" in lower or
        "under professor" in lower or
        "under faculty" in lower or
        "faculty mentor" in lower
    ):
        return 4, ["In-house/faculty project found"], [], []

    return (
        0,
        [],
        ["In-house faculty project missing"],
        ["Mention any project done under faculty guidance"]
    )


def score_membership(lower):
    bodies = ["ieee", "acm", "iete", "iet", "iei", "csi", "iste"]

    if any(body in lower for body in bodies):
        return 2, ["Professional body membership found"], [], []

    return (
        0,
        [],
        ["Professional body membership missing"],
        ["Add IEEE/ACM/CSI/ISTE/IEI membership if available"]
    )


def score_ccc(lower):
    match = re.search(r"ccc\s*rank[^0-9]*(\d+)", lower)

    if not match:
        return 0, [], ["CCC rank missing"], ["Add CCC rank if available"]

    rank = int(match.group(1))

    if rank <= 20:
        marks = 10
    elif rank <= 30:
        marks = 9
    elif rank <= 40:
        marks = 8
    elif rank <= 50:
        marks = 7
    elif rank <= 99:
        marks = 6
    elif rank <= 100:
        marks = 5
    elif rank <= 125:
        marks = 3
    elif rank <= 150:
        marks = 2
    else:
        marks = 1

    return marks, ["CCC rank found"], [], []


def add_category_result(result, score, strong, missing, suggestions):
    marks, s, m, sug = result
    score += marks
    strong.extend(s)
    missing.extend(m)
    suggestions.extend(sug)
    return score


# ---------------- MAIN FUNCTION ----------------

def score_resume(text, filename):
    lower = clean_text(text)

    score = 0
    strong = []
    missing = []
    suggestions = []

    name = extract_name(text, filename)
    reg_no = extract_register_number(text, filename)

    if reg_no == "Not Found":
        missing.append("Register number missing")
        suggestions.append("Rename file as YOUR NAME - YOUR REGISTER NUMBER")

    tenth = find_10th_percentage(text)
    twelfth = find_12th_percentage(text)
    cgpa = find_cgpa(text)

    tenth_marks = academic_percentage_score(tenth)
    twelfth_marks = academic_percentage_score(twelfth)
    cgpa_marks = cgpa_score(cgpa)

    score += tenth_marks + twelfth_marks + cgpa_marks

    if tenth is not None:
        strong.append(f"10th percentage found: {tenth}%")
    else:
        missing.append("10th percentage missing")
        suggestions.append("Add 10th percentage / Class X / SSC percentage")

    if twelfth is not None:
        strong.append(f"12th percentage found: {twelfth}%")
    else:
        missing.append("12th percentage missing")
        suggestions.append("Add 12th percentage / HSC / Higher Secondary percentage")

    if cgpa is not None:
        strong.append(f"CGPA found: {cgpa}")
    else:
        missing.append("CGPA missing")
        suggestions.append("Mention current CGPA clearly")

    score = add_category_result(score_github(lower), score, strong, missing, suggestions)
    score = add_category_result(score_coding_platform(lower), score, strong, missing, suggestions)
    score = add_category_result(score_internship(lower), score, strong, missing, suggestions)
    score = add_category_result(score_certifications(lower), score, strong, missing, suggestions)
    score = add_category_result(score_projects(lower), score, strong, missing, suggestions)
    score = add_category_result(score_fsd(lower), score, strong, missing, suggestions)
    score = add_category_result(score_hackathon(lower), score, strong, missing, suggestions)
    score = add_category_result(score_inhouse(lower), score, strong, missing, suggestions)
    score = add_category_result(score_membership(lower), score, strong, missing, suggestions)
    score = add_category_result(score_ccc(lower), score, strong, missing, suggestions)

    return {
        "name": name,
        "registerNumber": reg_no,
        "fileName": filename,
        "score": round(min(score, 100), 2),
        "strongAreas": strong[:7],
        "missingAreas": missing[:7],
        "suggestions": suggestions[:7]
    }