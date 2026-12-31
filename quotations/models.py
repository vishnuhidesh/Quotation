from datetime import date
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

DEFAULT_INTRO = "This letter is to present you the quotation for the proposed engineering works."


class CompanyProfile(models.Model):
    """Letterhead details. There is only ever one row; edit it under 'Letterhead'."""

    name = models.CharField(max_length=120, default="Hidesh NT")
    tagline = models.CharField(
        max_length=160, blank=True, default="IRON FABRICATION AND ENGINEERING WORKS"
    )
    address = models.CharField(max_length=200, blank=True, default="Edachova, Kakkad, Kannur-2")
    phone = models.CharField(max_length=40, blank=True, default="+91 9846512563")
    email = models.EmailField(blank=True, default="hidesh1965@gmail.com")
    tab_label = models.CharField(
        "Corner tab text",
        max_length=30,
        blank=True,
        default="General",
        help_text="Small dark tab in the top-right corner. Leave empty to hide it.",
    )
    signoff_business = models.CharField(
        "Business name under signature",
        max_length=160,
        blank=True,
        default="Iron Fabrication and Engineering Works",
    )

    class Meta:
        verbose_name = "company profile"

    def __str__(self):
        return self.name

    @classmethod
    def get_solo(cls):
        obj = cls.objects.first()
        return obj or cls.objects.create()

    @property
    def contact_line(self):
        return "  |  ".join(p for p in (self.address, self.phone, self.email) if p)


class Quotation(models.Model):
    reference = models.CharField("Reference no.", max_length=30, blank=True)
    date = models.DateField(default=date.today)
    recipient_name = models.CharField(max_length=160)
    recipient_address = models.TextField(
        blank=True, help_text="One line per row, e.g. area on one line, town on the next."
    )
    intro = models.TextField(default=DEFAULT_INTRO)
    scope_of_work = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.recipient_name} ({self.date:%d/%m/%Y})"

    def get_absolute_url(self):
        return reverse("quotation_detail", args=[self.pk])

    @property
    def total(self):
        return sum((c.amount for c in self.cost_items.all()), Decimal("0"))

    @property
    def address_lines(self):
        return [ln.strip() for ln in self.recipient_address.splitlines() if ln.strip()]


class MaterialItem(models.Model):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name="materials")
    name = models.CharField(max_length=200)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class CostItem(models.Model):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name="cost_items")
    description = models.CharField(max_length=200, help_text="e.g. Total material cost")
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"), message="Amount cannot be negative.")],
    )

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.description}: {self.amount}"
