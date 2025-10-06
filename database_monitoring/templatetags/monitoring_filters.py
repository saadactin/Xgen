from django import template
from django.utils.safestring import mark_safe

register = template.Library()

@register.filter
def div(value, arg):
    """Divide the value by the argument"""
    try:
        return float(value) / float(arg)
    except (ValueError, ZeroDivisionError):
        return 0

@register.filter
def mul(value, arg):
    """Multiply the value by the argument"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def percentage(value, total):
    """Calculate percentage of value/total"""
    try:
        if float(total) == 0:
            return 0
        return (float(value) / float(total)) * 100
    except (ValueError, TypeError):
        return 0

@register.filter
def bytes_to_mb(value):
    """Convert bytes to megabytes"""
    try:
        return float(value) / (1024 * 1024)
    except (ValueError, TypeError):
        return 0

@register.filter
def kb_to_mb(value):
    """Convert kilobytes to megabytes"""
    try:
        return float(value) / 1024
    except (ValueError, TypeError):
        return 0

@register.filter
def default_if_none(value, default):
    """Return default if value is None"""
    return value if value is not None else default 