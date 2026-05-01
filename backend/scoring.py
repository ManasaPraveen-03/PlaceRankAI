import re
import os


def clean_text(text):
    return text.lower().replace("\n", " ")


def extract_register_number_from_filename(filename):
    name = os.path.splitext(filename)[0].upper()

    # Handles:
    # MANASA - RA2411028010049
    # MANASA_RA2411028010049
    # MANASA RA2411028010049
    # MANASA-RA2411028010049
    # MANASA (RA2411028010049)
    # manasa(RA2411028010049)
    
    match = re.search(r"RA\d{13}", name)

    if match:
        return match.group(0)

    return None


def extract_name_from_filename(filename):
    name = os.path.splitext(filename)[0]

    # Remove register number if present
    name = re.sub(r"RA\d{13}", "", name, flags=re.I)

    # Remove separators
    name = name.replace("_", " ").replace("-", " ")

    # Clean extra spaces
    name = re.sub(r"\s+", " ", name).strip()

    if name:
        return name.title()

    return "Name Not Found"


def extract_name(text, filename):
    filename_name = extract_name_from_filename(filename)

    if filename_name != "Name Not Found":
        return filename_name

    lines = [line.strip() for line in text.splitlines() if line.strip()]

    bad_words = [
        "resume", "curriculum", "vitae", "email", "phone",
        "linkedin", "github", "portfolio", "objective"
    ]

    for line in lines[:10]:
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


def find_percentage(text, labels):
    for label in labels:
        pattern = rf"{label}[^0-9]*(\d{{2,3}}(?:\.\d+)?)"
        match = re.search(pattern, text, re.I)
        if match:
            return float(match.group(1))
    return None


def find_cgpa(text):
    patterns = [
        r"cgpa[^0-9]*(\d(?:\.\d{1,2})?)",
        r"gpa[^0-9]*(\d(?:\.\d{1,2})?)"
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return float(match.group(1))

    return None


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

    tenth = find_percentage(text, ["10th", "class 10", "ssc", "secondary"])
    twelfth = find_percentage(text, ["12th", "class 12", "hsc", "higher secondary"])
    cgpa = find_cgpa(text)

    tenth_marks = academic_percentage_score(tenth)
    twelfth_marks = academic_percentage_score(twelfth)
    cgpa_marks = cgpa_score(cgpa)

    score += tenth_marks + twelfth_marks + cgpa_marks

    if tenth:
        strong.append("10th percentage found")
    else:
        missing.append("10th percentage missing")
        suggestions.append("Add 10th percentage")

    if twelfth:
        strong.append("12th percentage found")
    else:
        missing.append("12th percentage missing")
        suggestions.append("Add 12th percentage")

    if cgpa:
        strong.append("CGPA found")
    else:
        missing.append("CGPA missing")
        suggestions.append("Mention current CGPA clearly")

    github_marks = 0
    if "github" in lower:
        github_marks += 5
        strong.append("GitHub profile mentioned")

        repo_match = re.search(r"(\d+)\s*(repositories|repos|projects)", lower)
        if repo_match:
            repos = int(repo_match.group(1))
            if repos > 20:
                github_marks += 5
            elif repos >= 16:
                github_marks += 4
            elif repos >= 11:
                github_marks += 3
            elif repos >= 6:
                github_marks += 2
            else:
                github_marks += 1

        if "collaboration" in lower or "collaborated" in lower or "team project" in lower:
            github_marks += 3

        if "open source" in lower or "community" in lower:
            github_marks += 2
    else:
        missing.append("GitHub profile missing")
        suggestions.append("Add GitHub link and mention repositories/contributions")

    score += min(github_marks, 15)

    coding_marks = 0
    platforms = ["leetcode", "hackerrank", "codechef", "geeksforgeeks", "gfg", "codeforces"]

    if any(p in lower for p in platforms):
        strong.append("Coding platform profile found")
        coding_marks += 3

        badge_match = re.search(r"(\d+)\s*(badges|badge|stars|recognitions)", lower)
        if badge_match:
            badges = int(badge_match.group(1))
            coding_marks += min(badges, 5)

        solved_match = re.search(r"(\d+)\s*(problems|questions|medium|difficult)", lower)
        if solved_match:
            solved = int(solved_match.group(1))
            if solved > 20:
                coding_marks += 5
            elif solved >= 16:
                coding_marks += 4
            elif solved >= 11:
                coding_marks += 3
            elif solved >= 6:
                coding_marks += 2
            else:
                coding_marks += 1
    else:
        missing.append("Coding platform details missing")
        suggestions.append("Add LeetCode/HackerRank/CodeChef profile with badges and solved count")

    score += min(coding_marks, 10)

    internship_marks = 0
    if "internship" in lower or "intern" in lower:
        strong.append("Internship experience found")

        if "iit" in lower or "nit" in lower:
            internship_marks += 5
        elif "fortune 500" in lower:
            internship_marks += 4
        elif "placement process" in lower or "srm placement" in lower:
            internship_marks += 5
        elif "company" in lower or "startup" in lower:
            internship_marks += 3

        if "3 months" in lower or "three months" in lower:
            internship_marks += 3
        elif "1 month" in lower or "2 months" in lower:
            internship_marks += 2

        if "paid" in lower:
            internship_marks += 1
    else:
        missing.append("Internship missing")
        suggestions.append("Add internship details with company name and duration")

    score += min(internship_marks, 10)

    cert_marks = 0
    cert_keywords = {
        "cisco": 5, "ccna": 5, "ccnp": 5, "redhat": 5, "ibm": 5,
        "nptel": 3, "coursera": 2, "java": 1, "python": 1,
        "c++": 1, "c programming": 1, "udemy": 0.5,
        "azure": 2, "aws": 2
    }

    for key, value in cert_keywords.items():
        if key in lower:
            cert_marks += value

    if cert_marks > 0:
        strong.append("Certifications found")
    else:
        missing.append("Certifications missing")
        suggestions.append("Add certifications like NPTEL, Cisco, AWS, Azure, Coursera")

    score += min(cert_marks, 15)

    project_marks = 0
    if "project" in lower or "projects" in lower:
        strong.append("Projects found")
        if "iit" in lower or "nit" in lower or "drdo" in lower:
            project_marks = 5
        elif "government" in lower:
            project_marks = 4
        elif "web application" in lower or "mobile application" in lower or "android" in lower:
            project_marks = 3
        else:
            project_marks = 2
    else:
        missing.append("Projects missing")
        suggestions.append("Add at least 2 to 3 good academic/technical projects")

    score += project_marks

    fsd_words = ["full stack", "react", "node", "express", "mysql", "mongodb", "backend", "frontend"]
    if sum(1 for word in fsd_words if word in lower) >= 3:
        score += 5
        strong.append("Full-stack development experience found")
    else:
        missing.append("Full-stack project not clear")
        suggestions.append("Mention one full-stack project with frontend, backend and database")

    hack_marks = 0
    if "hackathon" in lower or "coding competition" in lower:
        strong.append("Hackathon/coding competition found")
        if "first prize" in lower or "winner" in lower:
            hack_marks = 5
        elif "second prize" in lower or "runner" in lower:
            hack_marks = 4
        elif "third prize" in lower:
            hack_marks = 3
        else:
            hack_marks = 2
    else:
        missing.append("Hackathon participation missing")
        suggestions.append("Add hackathons or coding competitions participated/won")

    score += min(hack_marks, 10)

    if "faculty" in lower or "srmist" in lower or "under professor" in lower:
        score += 4
        strong.append("In-house/faculty project found")
    else:
        missing.append("In-house faculty project missing")
        suggestions.append("Mention any project done under faculty guidance")

    bodies = ["ieee", "acm", "iete", "iet", "csi", "iste"]
    if any(body in lower for body in bodies):
        score += 2
        strong.append("Professional body membership found")
    else:
        missing.append("Professional body membership missing")
        suggestions.append("Add IEEE/ACM/CSI/ISTE membership if available")

    ccc_match = re.search(r"ccc\s*rank[^0-9]*(\d+)", lower)
    if ccc_match:
        rank = int(ccc_match.group(1))

        if rank <= 20:
            score += 10
        elif rank <= 30:
            score += 9
        elif rank <= 40:
            score += 8
        elif rank <= 50:
            score += 7
        elif rank <= 99:
            score += 6
        elif rank <= 100:
            score += 5
        elif rank <= 125:
            score += 3
        elif rank <= 150:
            score += 2
        else:
            score += 1

        strong.append("CCC rank found")
    else:
        missing.append("CCC rank missing")
        suggestions.append("Add CCC rank if available")

    return {
        "name": name,
        "registerNumber": reg_no,
        "fileName": filename,
        "score": round(min(score, 100), 2),
        "strongAreas": strong[:5],
        "missingAreas": missing[:6],
        "suggestions": suggestions[:6]
    }