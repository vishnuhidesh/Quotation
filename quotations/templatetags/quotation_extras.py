from decimal import Decimal
from django import template

from quotations.utils import amount_in_words, format_inr

register = template.Library()


@register.filter
def inr(value):
    """Format a number in Indian rupee grouping (e.g. 1,03,920)."""
    if value is None or value == "":
        return "0"
    try:
        return format_inr(Decimal(value))
    except Exception:
        return value


@register.filter
def inr_words(value):
    """Convert a rupee amount into Indian English words."""
    if value is None or value == "":
        return ""
    try:
        return amount_in_words(Decimal(value))
    except Exception:
        return ""
