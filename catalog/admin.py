from django.contrib import admin

from .admin_mixins import NoPopupMixin

from .models import Car, CarOption, Manufacturer

class CarInline(NoPopupMixin, admin.TabularInline):
    model = Car
    fields = ['model', 'year', 'vin', 'price', 'status']
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True
    verbose_name_plural = 'Автомобили производителя (добавляются в разделе «Автомобили»)'

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Manufacturer)
class ManufacturerAdmin(NoPopupMixin, admin.ModelAdmin):
    list_display = ['name', 'country', 'founded_year']
    search_fields = ['name', 'country']
    inlines = [CarInline]


@admin.register(CarOption)
class CarOptionAdmin(NoPopupMixin, admin.ModelAdmin):
    search_fields = ['name']


@admin.register(Car)
class CarAdmin(NoPopupMixin, admin.ModelAdmin):
    list_display = ['__str__', 'vin', 'body_type', 'fuel_type', 'price', 'status']
    list_filter = ['status', 'manufacturer', 'body_type', 'fuel_type', 'transmission']
    list_editable = ['status']
    search_fields = ['model', 'vin', 'manufacturer__name', 'color']
    filter_horizontal = ['options']
    fieldsets = [
        ('Основное', {'fields': ['manufacturer', 'model', 'year', 'vin', 'color', 'price', 'status']}),
        ('Характеристики', {'fields': [
            'body_type', 'fuel_type', 'transmission', 'engine_volume', 'power', 'mileage',
        ]}),
        ('Комплектация и описание', {'fields': ['options', 'description']}),
    ]
