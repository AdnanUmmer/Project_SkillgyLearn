from django import template

register = template.Library()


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
