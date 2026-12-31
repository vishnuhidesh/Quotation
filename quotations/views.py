from decimal import Decimal
import re
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from .forms import CompanyProfileForm, CostItemFormSet, MaterialFormSet, QuotationForm
from .models import CompanyProfile, CostItem, DEFAULT_INTRO, MaterialItem, Quotation
from .pdf import build_quotation_pdf


@login_required
def quotation_list(request):
    q = request.GET.get("q", "").strip()
    sort = request.GET.get("sort", "newest").strip()
    quotations_qs = Quotation.objects.prefetch_related("cost_items", "materials")
    if q:
        quotations_qs = quotations_qs.filter(
            Q(recipient_name__icontains=q)
            | Q(reference__icontains=q)
            | Q(recipient_address__icontains=q)
        )

    if sort == "oldest":
        quotations_qs = quotations_qs.order_by("date", "id")
    elif sort == "client":
        quotations_qs = quotations_qs.order_by("recipient_name", "-date")

    quotations = list(quotations_qs)
    if sort == "highest":
        quotations.sort(key=lambda item: item.total, reverse=True)

    total_value = sum((item.total for item in quotations), Decimal("0"))
    latest_date = max((item.date for item in quotations), default=None)

    return render(
        request,
        "quotations/quotation_list.html",
        {
            "quotations": quotations,
            "q": q,
            "sort": sort,
            "total_count": len(quotations),
            "total_value": total_value,
            "latest_date": latest_date,
        },
    )


def _save_form(request, instance=None):
    form = QuotationForm(request.POST or None, instance=instance)
    materials = MaterialFormSet(request.POST or None, instance=instance, prefix="materials")
    costs = CostItemFormSet(request.POST or None, instance=instance, prefix="costs")
    if request.method == "POST" and form.is_valid() and materials.is_valid() and costs.is_valid():
        with transaction.atomic():
            quotation = form.save()
            materials.instance = quotation
            costs.instance = quotation
            materials.save()
            costs.save()
        return quotation, form, materials, costs
    return None, form, materials, costs


@login_required
def quotation_create(request):
    quotation, form, materials, costs = _save_form(request)
    if quotation:
        messages.success(request, "Quotation saved.")
        return redirect(quotation)
    return render(
        request,
        "quotations/quotation_form.html",
        {
            "form": form,
            "materials": materials,
            "costs": costs,
            "title": "New quotation",
            "default_intro": DEFAULT_INTRO,
        },
    )


@login_required
def quotation_update(request, pk):
    instance = get_object_or_404(Quotation, pk=pk)
    quotation, form, materials, costs = _save_form(request, instance)
    if quotation:
        messages.success(request, "Quotation updated.")
        return redirect(quotation)
    return render(
        request,
        "quotations/quotation_form.html",
        {
            "form": form,
            "materials": materials,
            "costs": costs,
            "title": f"Edit quotation – {instance.recipient_name}",
            "quotation": instance,
            "default_intro": DEFAULT_INTRO,
        },
    )


def _pdf_filename(quotation):
    safe = re.sub(r"[^A-Za-z0-9]+", "_", quotation.recipient_name).strip("_") or "Quotation"
    return f"{safe}_Quotation.pdf"


@login_required
def quotation_detail(request, pk):
    quotation = get_object_or_404(
        Quotation.objects.prefetch_related("cost_items", "materials"), pk=pk
    )
    return render(
        request,
        "quotations/quotation_detail.html",
        {
            "quotation": quotation,
            "pdf_filename": _pdf_filename(quotation),
        },
    )


@login_required
@xframe_options_sameorigin
def quotation_pdf(request, pk):
    quotation = get_object_or_404(
        Quotation.objects.prefetch_related("cost_items", "materials"), pk=pk
    )
    pdf = build_quotation_pdf(quotation)
    download_flag = request.GET.get("download", "").lower() in ("1", "true", "yes")
    disposition = "attachment" if download_flag else "inline"
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'{disposition}; filename="{_pdf_filename(quotation)}"'
    return response


@login_required
@require_POST
def quotation_duplicate(request, pk):
    original = get_object_or_404(Quotation, pk=pk)
    with transaction.atomic():
        copy = Quotation.objects.create(
            reference="", date=date.today(), recipient_name=original.recipient_name,
            recipient_address=original.recipient_address, intro=original.intro,
            scope_of_work=original.scope_of_work,
        )
        MaterialItem.objects.bulk_create(
            [MaterialItem(quotation=copy, name=m.name) for m in original.materials.all()])
        CostItem.objects.bulk_create(
            [CostItem(quotation=copy, description=c.description, amount=c.amount)
             for c in original.cost_items.all()])
    messages.success(request, "Copy created – update the details below.")
    return redirect("quotation_update", pk=copy.pk)


@login_required
def quotation_delete(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    if request.method == "POST":
        quotation.delete()
        messages.success(request, "Quotation deleted.")
        return redirect("quotation_list")
    return render(request, "quotations/quotation_confirm_delete.html", {"quotation": quotation})


@login_required
def company_settings(request):
    profile = CompanyProfile.get_solo()
    form = CompanyProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Letterhead updated.")
        return redirect("quotation_list")
    return render(request, "quotations/company_form.html", {"form": form})
