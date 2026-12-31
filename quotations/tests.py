from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import CompanyProfile, CostItem, MaterialItem, Quotation
from .pdf import build_quotation_pdf
from .utils import amount_in_words, format_inr


class UtilsTests(TestCase):
    def test_indian_grouping(self):
        self.assertEqual(format_inr(Decimal("103920")), "1,03,920")
        self.assertEqual(format_inr(Decimal("148920")), "1,48,920")
        self.assertEqual(format_inr(Decimal("45000")), "45,000")
        self.assertEqual(format_inr(Decimal("999")), "999")
        self.assertEqual(format_inr(Decimal("12345678.50")), "1,23,45,678.50")

    def test_negative_amounts_do_not_crash(self):
        self.assertEqual(format_inr(Decimal("-123")), "-123")
        self.assertEqual(format_inr(Decimal("-1234.50")), "-1,234.50")
        self.assertEqual(format_inr(Decimal("-0.00")), "0")
        self.assertEqual(amount_in_words(Decimal("-500")), "Minus Rupees Five Hundred Only")
        self.assertEqual(amount_in_words(Decimal("-0.50")), "Minus Rupees Zero and Fifty Paise Only")
        self.assertEqual(amount_in_words(Decimal("-0.00")), "Rupees Zero Only")

    def test_amount_in_words_matches_sample(self):
        self.assertEqual(amount_in_words(Decimal("103920")),
                         "Rupees One Lakh Three Thousand Nine Hundred and Twenty Only")
        self.assertEqual(amount_in_words(Decimal("45000")), "Rupees Forty-Five Thousand Only")
        self.assertEqual(amount_in_words(Decimal("148920")),
                         "Rupees One Lakh Forty-Eight Thousand Nine Hundred and Twenty Only")
        self.assertEqual(amount_in_words(Decimal("125100")),
                         "Rupees One Lakh Twenty-Five Thousand One Hundred Only")
        self.assertEqual(amount_in_words(Decimal("334283")),
                         "Rupees Three Lakhs Thirty-Four Thousand Two Hundred and Eighty-Three Only")


class AppTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("jake", password="pw12345!")
        self.client.login(username="jake", password="pw12345!")

    def _post_data(self):
        return {
            "date": "2026-12-08", "reference": "", "recipient_name": "Seascape Apartments",
            "recipient_address": "Payyambalam\nKannur",
            "intro": "This letter is to present you the quotation for the proposed engineering works.",
            "scope_of_work": "Dismantling old brackets & replacing with new <stainless> ones.",
            "materials-TOTAL_FORMS": "2", "materials-INITIAL_FORMS": "0",
            "materials-MIN_NUM_FORMS": "0", "materials-MAX_NUM_FORMS": "1000",
            "materials-0-name": "Stainless Steel Threaded Rods", "materials-1-name": "Stainless Steel Nuts",
            "costs-TOTAL_FORMS": "2", "costs-INITIAL_FORMS": "0",
            "costs-MIN_NUM_FORMS": "0", "costs-MAX_NUM_FORMS": "1000",
            "costs-0-description": "Total material cost", "costs-0-amount": "103920",
            "costs-1-description": "Total labour charge", "costs-1-amount": "45000",
        }

    def test_login_required(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("quotation_list")).status_code, 302)

    def test_create_and_pdf(self):
        resp = self.client.post(reverse("quotation_create"), self._post_data())
        q = Quotation.objects.get()
        self.assertRedirects(resp, q.get_absolute_url())
        self.assertEqual(q.total, Decimal("148920"))
        self.assertEqual(q.materials.count(), 2)
        pdf = self.client.get(reverse("quotation_pdf", args=[q.pk]))
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertEqual(pdf["X-Frame-Options"], "SAMEORIGIN")
        self.assertTrue(pdf.content.startswith(b"%PDF"))

    def test_requires_a_cost_line(self):
        data = self._post_data()
        data["costs-0-description"] = data["costs-0-amount"] = ""
        data["costs-1-description"] = data["costs-1-amount"] = ""
        resp = self.client.post(reverse("quotation_create"), data)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Quotation.objects.count(), 0)

    def test_rejects_negative_cost_amount(self):
        data = self._post_data()
        data["costs-0-amount"] = "-100"
        resp = self.client.post(reverse("quotation_create"), data)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Amount cannot be negative.")
        self.assertEqual(Quotation.objects.count(), 0)

    def test_deleted_row_stays_hidden_on_validation_error(self):
        data = self._post_data()
        data["recipient_name"] = ""  # force validation error
        data["materials-0-DELETE"] = "on"
        resp = self.client.post(reverse("quotation_create"), data)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'class="row mat hidden"')

    def test_download_query_flag_parsing(self):
        q = Quotation.objects.create(recipient_name="Test Client", date=date(2026, 1, 1))
        CostItem.objects.create(quotation=q, description="Labour", amount=100)
        inline = self.client.get(reverse("quotation_pdf", args=[q.pk]), {"download": "0"})
        self.assertTrue(inline["Content-Disposition"].startswith("inline;"))
        attach = self.client.get(reverse("quotation_pdf", args=[q.pk]), {"download": "1"})
        self.assertTrue(attach["Content-Disposition"].startswith("attachment;"))

    def test_long_quote_and_recipient_paginate(self):
        import re
        q = Quotation.objects.create(
            recipient_name="Very Long Apartment Owners Association Name " * 3,
            recipient_address="Near the Old Harbour Road Landmark Building " * 3,
            date=date(2026, 1, 1),
            scope_of_work="Work item. " * 900,
        )
        CostItem.objects.create(quotation=q, description="Labour", amount=100)
        CostItem.objects.create(quotation=q, description="Material", amount=200)
        pdf = build_quotation_pdf(q)
        pages = re.findall(rb"/Type\s*/Page[^s]", pdf)
        self.assertGreater(len(pages), 1)
        self.assertTrue(pdf.startswith(b"%PDF"))

    def test_pdf_without_cost_items_renders(self):
        q = Quotation.objects.create(recipient_name="No Costs", date=date(2026, 1, 1))
        pdf = build_quotation_pdf(q)
        self.assertTrue(pdf.startswith(b"%PDF"))

    def test_company_profile_admin_singleton(self):
        from django.contrib import admin
        from django.test import RequestFactory
        ma = admin.site._registry[CompanyProfile]
        req = RequestFactory().get("/admin/")
        CompanyProfile.objects.all().delete()
        self.assertTrue(ma.has_add_permission(req))
        CompanyProfile.get_solo()
        self.assertFalse(ma.has_add_permission(req))

    def test_duplicate_and_delete(self):
        q = Quotation.objects.create(recipient_name="X", date=date(2026, 1, 1))
        MaterialItem.objects.create(quotation=q, name="Rod")
        CostItem.objects.create(quotation=q, description="Labour", amount=100)
        self.client.post(reverse("quotation_duplicate", args=[q.pk]))
        self.assertEqual(Quotation.objects.count(), 2)
        copy = Quotation.objects.exclude(pk=q.pk).get()
        self.assertEqual(copy.cost_items.count(), 1)
        self.client.post(reverse("quotation_delete", args=[copy.pk]))
        self.assertEqual(Quotation.objects.count(), 1)

    def test_long_quote_paginates(self):
        q = Quotation.objects.create(recipient_name="Big Client", date=date(2026, 1, 1),
                                     scope_of_work="Work item. " * 400)
        CostItem.objects.create(quotation=q, description="Labour", amount=100)
        CostItem.objects.create(quotation=q, description="Material", amount=200)
        import re
        pages = re.findall(rb"/Type\s*/Page[^s]", build_quotation_pdf(q))
        self.assertGreater(len(pages), 1)

    def test_pages_render(self):
        q = Quotation.objects.create(recipient_name="X", date=date(2026, 1, 1))
        CostItem.objects.create(quotation=q, description="Labour", amount=100)
        for name, args in [("quotation_list", []), ("quotation_create", []), ("company_settings", []),
                           ("quotation_detail", [q.pk]), ("quotation_update", [q.pk]),
                           ("quotation_delete", [q.pk])]:
            resp = self.client.get(reverse(name, args=args))
            self.assertEqual(resp.status_code, 200, name)
            self.assertContains(resp, "/static/quotations/css/app.css")

    def test_list_stats_search_and_sort(self):
        q1 = Quotation.objects.create(recipient_name="Alpha Works", reference="REF-1", date=date(2026, 1, 1))
        CostItem.objects.create(quotation=q1, description="Fabrication", amount=103920)
        q2 = Quotation.objects.create(recipient_name="Beta Builders", reference="REF-2", date=date(2026, 2, 1))
        CostItem.objects.create(quotation=q2, description="Installation", amount=45000)

        resp = self.client.get(reverse("quotation_list"))
        self.assertEqual(resp.context["total_count"], 2)
        self.assertEqual(resp.context["total_value"], Decimal("148920"))
        self.assertContains(resp, "1,48,920")

        resp_highest = self.client.get(reverse("quotation_list"), {"sort": "highest"})
        self.assertEqual([x.pk for x in resp_highest.context["quotations"]], [q1.pk, q2.pk])

        resp_ref = self.client.get(reverse("quotation_list"), {"q": "REF-2"})
        self.assertEqual([x.pk for x in resp_ref.context["quotations"]], [q2.pk])

    def test_template_filters(self):
        from .templatetags.quotation_extras import inr, inr_words
        self.assertEqual(inr(Decimal("103920")), "1,03,920")
        self.assertEqual(inr(None), "0")
        self.assertEqual(inr_words(Decimal("45000")), "Rupees Forty-Five Thousand Only")
