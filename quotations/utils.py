"""Indian-style number formatting and amount-in-words helpers."""
from decimal import Decimal, ROUND_HALF_UP

_ONES = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
    "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen",
    "Eighteen", "Nineteen",
]
_TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def _below_100(n):
    if n < 20:
        return _ONES[n]
    tens, ones = divmod(n, 10)
    return _TENS[tens] + (f"-{_ONES[ones]}" if ones else "")


def _below_1000(n):
    hundreds, rest = divmod(n, 100)
    parts = []
    if hundreds:
        parts.append(f"{_ONES[hundreds]} Hundred")
    if rest:
        if hundreds:
            parts.append("and")
        parts.append(_below_100(rest))
    return " ".join(parts)


def number_to_words(n):
    """1,03,920 -> 'One Lakh Three Thousand Nine Hundred and Twenty'."""
    n = int(n)
    if n < 0:
        return f"Minus {number_to_words(-n)}"
    if n == 0:
        return "Zero"
    crore, n = divmod(n, 10_000_000)
    lakh, n = divmod(n, 100_000)
    thousand, n = divmod(n, 1000)
    parts = []
    if crore:
        parts.append(f"{number_to_words(crore)} {'Crores' if crore > 1 else 'Crore'}")
    if lakh:
        parts.append(f"{_below_100(lakh)} {'Lakhs' if lakh > 1 else 'Lakh'}")
    if thousand:
        parts.append(f"{_below_100(thousand)} Thousand")
    if n:
        if parts and n < 100:
            parts.append("and")
        parts.append(_below_1000(n))
    return " ".join(parts)


def _split(amount):
    amount = Decimal(amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    negative = amount < 0
    rupees, paise = divmod(int(abs(amount) * 100), 100)
    return negative, rupees, paise


def format_inr(amount):
    """Decimal('103920') -> '1,03,920'  (paise shown only when non-zero)."""
    negative, rupees, paise = _split(amount)
    s = str(rupees)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups + [tail])
    formatted = f"{s}.{paise:02d}" if paise else s
    return f"-{formatted}" if negative and (rupees or paise) else formatted


def amount_in_words(amount):
    """Decimal('45000') -> 'Rupees Forty-Five Thousand Only'."""
    negative, rupees, paise = _split(amount)
    prefix = "Minus Rupees" if negative and (rupees or paise) else "Rupees"
    words = f"{prefix} {number_to_words(rupees)}"
    if paise:
        words += f" and {_below_100(paise)} Paise"
    return words + " Only"
