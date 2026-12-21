from urllib.parse import quote

from django import template
from django.conf import settings

register = template.Library()


@register.simple_tag
def enquiry_mailto(course):
    """mailto: link to CONTACT_EMAIL with the course name pre-filled, or "" if no email is set."""
    if not settings.CONTACT_EMAIL:
        return ""
    subject = f"Enquiry: {course.title}"
    body = (
        "Hi Skillgy team,\n\n"
        f"I'd like to know more about {course.title} (fees and next batch).\n\n"
        "Name:\nPhone:\n"
    )
    return f"mailto:{settings.CONTACT_EMAIL}?subject={quote(subject)}&body={quote(body)}"


@register.filter
def inr(value):
    """Format whole rupees with Indian digit grouping: 124999 -> ₹1,24,999."""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return value
    if n == 0:
        return "Free"
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups) + "," + tail
    return f"{'-' if n < 0 else ''}₹{s}"
