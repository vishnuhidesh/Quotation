from decimal import Decimal

from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory

from .models import CompanyProfile, CostItem, MaterialItem, Quotation


class CompanyProfileForm(forms.ModelForm):
    class Meta:
        model = CompanyProfile
        fields = "__all__"


class QuotationForm(forms.ModelForm):
    class Meta:
        model = Quotation
        fields = ["date", "reference", "recipient_name", "recipient_address", "intro", "scope_of_work"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "reference": forms.TextInput(attrs={"placeholder": "e.g. QT-2026-014"}),
            "recipient_name": forms.TextInput(attrs={"placeholder": "e.g. Seascape Apartments Association"}),
            "recipient_address": forms.Textarea(
                attrs={"rows": 2, "placeholder": "Payyambalam\nKannur - 670001"}
            ),
            "intro": forms.Textarea(attrs={"rows": 2}),
            "scope_of_work": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Describe the proposed fabrication, installation, or engineering works...",
                }
            ),
        }


class CostItemForm(forms.ModelForm):
    class Meta:
        model = CostItem
        fields = ["description", "amount"]
        widgets = {
            "description": forms.TextInput(attrs={"placeholder": "e.g. Total labour charge"}),
            "amount": forms.NumberInput(attrs={"placeholder": "Amount in ₹", "min": "0", "step": "0.01"}),
        }

    def clean_amount(self):
        amount = self.cleaned_data.get("amount")
        if amount is not None and amount < Decimal("0"):
            raise forms.ValidationError("Amount cannot be negative.")
        return amount


class RequireOneCostItem(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        live = [
            f for f in self.forms
            if f.cleaned_data and not f.cleaned_data.get("DELETE") and f.cleaned_data.get("description")
        ]
        if not live:
            raise forms.ValidationError("Add at least one cost line (e.g. material cost, labour charge).")


MaterialFormSet = inlineformset_factory(
    Quotation, MaterialItem, fields=["name"], extra=3, can_delete=True,
    widgets={"name": forms.TextInput(attrs={"placeholder": "e.g. Stainless Steel Brackets"})},
)

CostItemFormSet = inlineformset_factory(
    Quotation, CostItem, form=CostItemForm, extra=2, can_delete=True,
    formset=RequireOneCostItem,
)
