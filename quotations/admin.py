from django.contrib import admin

from .models import CompanyProfile, CostItem, MaterialItem, Quotation


class MaterialInline(admin.TabularInline):
    model = MaterialItem
    extra = 1


class CostInline(admin.TabularInline):
    model = CostItem
    extra = 1


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ("recipient_name", "date", "reference")
    inlines = [MaterialInline, CostInline]


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not CompanyProfile.objects.exists()
