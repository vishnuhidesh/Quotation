from django.urls import path

from . import views

urlpatterns = [
    path("", views.quotation_list, name="quotation_list"),
    path("new/", views.quotation_create, name="quotation_create"),
    path("letterhead/", views.company_settings, name="company_settings"),
    path("<int:pk>/", views.quotation_detail, name="quotation_detail"),
    path("<int:pk>/edit/", views.quotation_update, name="quotation_update"),
    path("<int:pk>/pdf/", views.quotation_pdf, name="quotation_pdf"),
    path("<int:pk>/duplicate/", views.quotation_duplicate, name="quotation_duplicate"),
    path("<int:pk>/delete/", views.quotation_delete, name="quotation_delete"),
]
