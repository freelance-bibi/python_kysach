from django.contrib import admin

from catalog.admin_mixins import NoPopupMixin

from .models import Customer, Deal, Manager, PurchaseRequest, TestDrive


@admin.register(Customer)
class CustomerAdmin(NoPopupMixin, admin.ModelAdmin):
    list_display = ['full_name', 'phone', 'email', 'user']
    search_fields = ['full_name', 'phone', 'email']


@admin.register(Manager)
class ManagerAdmin(NoPopupMixin, admin.ModelAdmin):
    list_display = ['full_name', 'position', 'phone', 'user']
    search_fields = ['full_name']


@admin.register(PurchaseRequest)
class PurchaseRequestAdmin(NoPopupMixin, admin.ModelAdmin):
    list_display = ['pk', 'customer', 'car', 'manager', 'status', 'created_at']
    list_filter = ['status', 'manager']
    search_fields = ['customer__full_name', 'car__model', 'car__manufacturer__name']
    autocomplete_fields = ['customer', 'car', 'manager']
    date_hierarchy = 'created_at'


@admin.register(TestDrive)
class TestDriveAdmin(NoPopupMixin, admin.ModelAdmin):
    list_display = ['car', 'customer', 'manager', 'scheduled_at', 'status']
    list_filter = ['status', 'manager']
    search_fields = ['customer__full_name', 'car__model']
    autocomplete_fields = ['customer', 'car', 'manager']


@admin.register(Deal)
class DealAdmin(NoPopupMixin, admin.ModelAdmin):
    list_display = ['contract_number', 'car', 'customer', 'manager', 'price', 'payment_method', 'deal_date']
    list_filter = ['payment_method', 'manager', 'deal_date']
    search_fields = ['contract_number', 'customer__full_name', 'car__model']
    autocomplete_fields = ['customer', 'car', 'manager', 'request']
    date_hierarchy = 'deal_date'
