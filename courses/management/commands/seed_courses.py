"""Load sample categories, courses and sessions.

Does nothing if any course already exists, so it is safe to run on every
deploy: it fills an empty site once and never overwrites admin edits.
Use --force to (re)load the samples anyway, updating them in place by slug.
"""

from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from courses.models import Category, Course, Session

CATEGORIES = [
    ("Artificial Intelligence", "artificial-intelligence", 1),
    ("Digital Marketing", "digital-marketing", 2),
    ("Data & Analytics", "data-analytics", 3),
    ("Productivity & Automation", "productivity-automation", 4),
]

COURSES = [
    {
        "slug": "ai-mastery",
        "title": "AI Mastery",
        "category": "artificial-intelligence",
        "tagline": "Go from AI-curious to the person your team asks. Eight weeks, live, hands-on.",
        "description": (
            "A live, cohort-based program for working professionals who want to use AI as a real "
            "part of their job, not a novelty. Each week you learn a capability, apply it to your own "
            "work between sessions, and bring results back to the group.\n\n"
            "We cover prompting properly, building custom assistants, AI for research, writing, data "
            "and presentations, no-code automation, and how to judge when AI output can be trusted. "
            "You finish with a portfolio of workflows you actually use."
        ),
        "outcomes": (
            "Write structured prompts that give consistent, usable output\n"
            "Build custom assistants for repeat tasks in your role\n"
            "Analyse spreadsheets and reports with AI, and check the answers\n"
            "Automate a real workflow end to end without code\n"
            "Spot hallucinations, data-privacy risks and when not to use AI\n"
            "Present an AI adoption plan for your team"
        ),
        "audience": (
            "Managers and team leads who want their team using AI well\n"
            "Marketers, analysts, consultants, HR and operations professionals\n"
            "Anyone who has tried ChatGPT and wants to go much further"
        ),
        "instructor_name": "Sample Instructor",
        "instructor_bio": "Placeholder bio. Replace in admin with the real instructor's background.",
        "level": "beginner",
        "format": "program",
        "duration_label": "8 weeks · 16 live sessions",
        "price_inr": 24999,
        "original_price_inr": 34999,
        "seats": 40,
        "is_featured": True,
        "accent": "purple",
        "sessions": {"count": 16, "weekdays": [1, 3], "start": time(19, 30), "minutes": 120,
                     "titles": ["Orientation & AI foundations", "Prompting that works", "Custom assistants",
                                "AI for research", "AI for writing & communication", "Working with data",
                                "Presentations & visuals", "Mid-program clinic", "No-code automation I",
                                "No-code automation II", "AI agents in practice", "Trust, risk & privacy",
                                "AI for your function", "Capstone build", "Capstone reviews", "Demo day"]},
    },
    {
        "slug": "ai-for-professionals-intro-workshop",
        "title": "AI for Professionals: Intro Workshop",
        "category": "artificial-intelligence",
        "tagline": "Two hours, live. Leave with five AI workflows you can use at work on Monday.",
        "description": (
            "A practical, no-jargon introduction for busy professionals. We set up the right tools, "
            "learn the prompting basics that matter, and build five workflows together: email, meeting "
            "notes, research, a spreadsheet task and a first-draft document.\n\n"
            "Ideal as a first step before AI Mastery."
        ),
        "outcomes": (
            "Understand what today's AI tools can and can't do\n"
            "Use a simple prompt framework for reliable results\n"
            "Build five ready-to-use workflows for everyday work\n"
            "Know the basics of using AI safely with company data"
        ),
        "audience": (
            "Professionals new to AI tools\n"
            "Anyone deciding whether AI Mastery is right for them"
        ),
        "instructor_name": "Sample Instructor",
        "instructor_bio": "Placeholder bio. Replace in admin with the real instructor's background.",
        "level": "beginner",
        "format": "workshop",
        "duration_label": "2 hours · 1 live session",
        "price_inr": 499,
        "original_price_inr": 999,
        "seats": 100,
        "is_featured": True,
        "accent": "orange",
        "sessions": {"count": 2, "weekdays": [5], "start": time(11, 0), "minutes": 120,
                     "titles": ["Intro workshop (batch A)", "Intro workshop (batch B)"]},
    },
    {
        "slug": "digital-marketing-accelerator",
        "title": "Digital Marketing Accelerator",
        "category": "digital-marketing",
        "tagline": "SEO, content, social and email, taught live by practitioners.",
        "description": (
            "A six-week program covering the full digital marketing stack for the Indian market, with "
            "weekly assignments on a live brand of your choice."
        ),
        "outcomes": (
            "Build a channel strategy and a 90-day content plan\n"
            "Run on-page and technical SEO basics\n"
            "Set up email journeys that convert\n"
            "Read analytics and report results to stakeholders"
        ),
        "audience": "Marketing executives and founders\nProfessionals moving into marketing roles",
        "instructor_name": "Sample Instructor",
        "level": "beginner",
        "format": "program",
        "duration_label": "6 weeks · 12 live sessions",
        "price_inr": 17999,
        "original_price_inr": 24999,
        "seats": 40,
        "accent": "orange",
        "sessions": {"count": 12, "weekdays": [2, 4], "start": time(20, 0), "minutes": 90, "titles": []},
    },
    {
        "slug": "performance-marketing-meta-google-ads",
        "title": "Performance Marketing: Meta & Google Ads",
        "category": "digital-marketing",
        "tagline": "Plan, launch and optimise paid campaigns that pay back.",
        "description": "Four weeks of hands-on campaign building, tracking and optimisation on Meta and Google Ads.",
        "outcomes": (
            "Structure campaigns and audiences correctly\n"
            "Set up conversion tracking\n"
            "Optimise for CPA and ROAS with real budgets"
        ),
        "audience": "Marketers who run or want to run paid campaigns\nD2C and small-business owners",
        "instructor_name": "Sample Instructor",
        "level": "intermediate",
        "format": "program",
        "duration_label": "4 weeks · 8 live sessions",
        "price_inr": 14999,
        "seats": 30,
        "accent": "purple",
        "sessions": {"count": 8, "weekdays": [1, 3], "start": time(20, 30), "minutes": 90, "titles": []},
    },
    {
        "slug": "data-analytics-excel-power-bi",
        "title": "Data Analytics with Excel & Power BI",
        "category": "data-analytics",
        "tagline": "Turn messy spreadsheets into dashboards your leadership reads.",
        "description": "Clean, model and visualise business data with Excel and Power BI, with AI assistance throughout.",
        "outcomes": (
            "Clean and shape data with Power Query\n"
            "Build data models and DAX measures\n"
            "Design dashboards that answer business questions"
        ),
        "audience": "Analysts, finance and operations professionals",
        "instructor_name": "Sample Instructor",
        "level": "intermediate",
        "format": "program",
        "duration_label": "6 weeks · 12 live sessions",
        "price_inr": 15999,
        "seats": 35,
        "accent": "purple",
        "sessions": {"count": 12, "weekdays": [6], "start": time(10, 0), "minutes": 150, "titles": []},
    },
    {
        "slug": "prompt-engineering-for-managers",
        "title": "Prompt Engineering for Managers",
        "category": "artificial-intelligence",
        "tagline": "A focused half-day on getting dependable output from AI.",
        "description": "A deep workshop on prompt patterns, evaluation and building a shared prompt library for your team.",
        "outcomes": "Use proven prompt patterns\nEvaluate output quality\nCreate a team prompt library",
        "audience": "Managers and team leads",
        "instructor_name": "Sample Instructor",
        "level": "intermediate",
        "format": "workshop",
        "duration_label": "4 hours · 1 live session",
        "price_inr": 2999,
        "seats": 50,
        "accent": "orange",
        "sessions": {"count": 1, "weekdays": [6], "start": time(14, 0), "minutes": 240, "titles": ["Workshop"]},
    },
    {
        "slug": "no-code-automation-zapier-make",
        "title": "No-code Automation with Zapier & Make",
        "category": "productivity-automation",
        "tagline": "Stop copy-pasting. Automate the boring half of your week.",
        "description": "Build automations that connect your email, sheets, CRM and AI tools, without writing code.",
        "outcomes": "Map processes worth automating\nBuild multi-step automations\nAdd AI steps safely",
        "audience": "Operations, sales and marketing professionals\nFreelancers and small-business owners",
        "instructor_name": "Sample Instructor",
        "level": "beginner",
        "format": "program",
        "duration_label": "3 weeks · 6 live sessions",
        "price_inr": 8999,
        "seats": 40,
        "accent": "purple",
        "sessions": {"count": 6, "weekdays": [2, 4], "start": time(19, 0), "minutes": 90, "titles": []},
    },
]


def _schedule(cfg):
    """Yield (start, end) datetimes for the next N matching weekdays, starting next week."""
    tz = timezone.get_current_timezone()
    day = timezone.localdate() + timedelta(days=7 - timezone.localdate().weekday())  # next Monday
    produced = 0
    while produced < cfg["count"]:
        if day.weekday() in cfg["weekdays"]:
            start = datetime.combine(day, cfg["start"], tzinfo=tz)
            yield start, start + timedelta(minutes=cfg["minutes"])
            produced += 1
        day += timedelta(days=1)


class Command(BaseCommand):
    help = "Load sample Skillgy courses and live sessions (safe to re-run)."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Load samples even if courses exist.")

    @transaction.atomic
    def handle(self, *args, **options):
        if Course.objects.exists() and not options["force"]:
            self.stdout.write("Courses already exist; skipping sample data (use --force to reload).")
            return
        cats = {}
        for name, slug, order in CATEGORIES:
            cats[slug], _ = Category.objects.update_or_create(slug=slug, defaults={"name": name, "order": order})

        for data in COURSES:
            data = dict(data)
            sched = data.pop("sessions")
            data["category"] = cats[data["category"]]
            course, created = Course.objects.update_or_create(slug=data.pop("slug"), defaults=data)
            if not course.sessions.exists():
                titles = sched["titles"]
                for i, (start, end) in enumerate(_schedule(sched)):
                    title = titles[i] if i < len(titles) else f"Session {i + 1}"
                    Session.objects.create(course=course, title=title, starts_at=start, ends_at=end)
            self.stdout.write(f"{'Created' if created else 'Updated'}: {course.title}")

        self.stdout.write(self.style.SUCCESS("Sample data loaded."))
