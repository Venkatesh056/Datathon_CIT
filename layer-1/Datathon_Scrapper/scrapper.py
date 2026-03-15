import os
import json
import difflib
import argparse
import re
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from sympy import content

# -----------------------------
# MODIFICATION 1
# Added the 3 real policy URLs
# -----------------------------

POLICIES = [
    {
        "payer": "AAFP",
        "policy_page": "non-covered-services",
        "url": "https://www.aafp.org/family-physician/practice-and-career/getting-paid/coding/non-covered-services.html"
    },
    {
        "payer": "HorizonBCBS",
        "policy_page": "urinalysis-evaluation-management",
        "url": "https://www.horizonblue.com/providers/policies-procedures/policies/reimbursement-policies-guidelines/urinalysis-evaluation-and-management-e-m-services"
    },
    {
        "payer": "Anthem",
        "policy_page": "venipuncture-reimbursement-update",
        "url": "https://providernews.anthem.com/new-york/articles/reimbursement-policy-update-laboratory-and-venipuncture-serv-9-18629"
    }
]

# Additional policies requested by user
POLICIES += [
    {
        "payer": "UHC",
        "policy_page": "register-certain-tests-phase-3-dex-z-codes",
        "url": "https://www.uhcprovider.com/en/resource-library/news/2024/register-certain-tests-phase-3-dex-z-codes.html"
    },
    {
        "payer": "Aetna",
        "policy_page": "medical-clinical-policy-bulletins",
        "url": "https://www.aetna.com/health-care-professionals/clinical-policy-bulletins/medical-clinical-policy-bulletins.html"
    },
    {
        "payer": "Hopkins",
        "policy_page": "reimbursement-policies",
        "url": "https://www.hopkinsmedicine.org/johns-hopkins-health-plans/providers-physicians/policies/reimbursement-policies"
    }
]


# -----------------------------
# storage folders
# -----------------------------

STORAGE_FOLDER = "storage"
OUTPUT_FILE = "output/changes.json"

os.makedirs(STORAGE_FOLDER, exist_ok=True)
os.makedirs("output", exist_ok=True)


# -----------------------------
# Scraper
# -----------------------------

def scrape_page(url):

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=False)

        context = browser.new_context(
            ignore_https_errors=True,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
        )

        page = context.new_page()

        # -----------------------------
        # MODIFICATION 2
        # Added wait_until="networkidle"
        # for dynamic insurance pages
        # -----------------------------
        page.goto(url, timeout=60000, wait_until="networkidle")

        html = page.content()

        browser.close()

    soup = BeautifulSoup(html, "html.parser")

    # remove scripts and styles
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()

    content = soup.find("article")

    if content:
        text = content.get_text(separator="\n")
    else:
        text = soup.get_text(separator="\n")

    return text


# -----------------------------
# Load previous version
# -----------------------------

def load_previous(file_path):

    if not os.path.exists(file_path):
        return ""

    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


# -----------------------------
# Save today version
# -----------------------------

def save_today(file_path, content):

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)


# -----------------------------
# Change detection
# -----------------------------

def detect_changes(old_text, new_text):

    diff = difflib.ndiff(
        old_text.splitlines(),
        new_text.splitlines()
    )

    changes = []

    for line in diff:

        if line.startswith("+ "):

            changes.append(line[2:])

    return changes


def slugify(text: str) -> str:
    # create a filesystem-friendly slug from url/path
    text = text.lower()
    text = re.sub(r"https?://", "", text)
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = text.strip("-")
    return text or "site"


# -----------------------------
# Pipeline
# -----------------------------

def run():

    results = []

    for policy in POLICIES:

        payer = policy["payer"]
        page_name = policy["policy_page"]
        url = policy["url"]

        print(f"Checking {payer} : {page_name}")

        today_text = scrape_page(url)

        file_path = f"{STORAGE_FOLDER}/{payer}_{page_name}.txt"

        yesterday_text = load_previous(file_path)

        changed_text = detect_changes(yesterday_text, today_text)

        if changed_text:

            results.append({
                "payer": payer,
                "policy_page": page_name,
                "changed_text": changed_text[:5]
            })

        save_today(file_path, today_text)

    with open(OUTPUT_FILE, "w") as f:
        json.dump(results, f, indent=4)

    print("Scraping completed.")


def scrape_and_record(url: str, payer: str = None, page_name: str = None):
    # scrape a single URL, save storage file, return result dict or None
    text = scrape_page(url)

    # derive payer/page_name when not provided
    if not payer:
        payer = slugify(url.split('/')[2])
    if not page_name:
        # use last part of path or slug of full path
        path = '/'.join(url.split('/')[3:])
        page_name = slugify(path or url)

    file_path = f"{STORAGE_FOLDER}/{payer}_{page_name}.txt"

    yesterday_text = load_previous(file_path)

    changed_text = detect_changes(yesterday_text, text)

    save_today(file_path, text)

    if changed_text:
        return {
            "payer": payer,
            "policy_page": page_name,
            "changed_text": changed_text[:5]
        }

    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape policy pages or a single URL.")
    parser.add_argument("--url", help="Single URL to scrape", default=None)
    parser.add_argument("--payer", help="Optional payer short name for single URL", default=None)
    parser.add_argument("--page", help="Optional policy page name for single URL", default=None)

    args = parser.parse_args()

    if args.url:
        print(f"Scraping single URL: {args.url}")
        result = scrape_and_record(args.url, payer=args.payer, page_name=args.page)

        # merge with existing output file
        existing = []
        if os.path.exists(OUTPUT_FILE):
            try:
                with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                    existing = json.load(f)
            except Exception:
                existing = []

        if result:
            existing.append(result)

        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=4)

        print("Single URL scrape completed.")
    else:
        run()