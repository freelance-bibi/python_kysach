from django.contrib import admin
from django.urls import include, path

admin.site.site_header = 'Администрирование автосалона'
admin.site.site_title = 'Автосалон'
admin.site.index_title = 'Управление данными автосалона'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('sales.urls')),
    path('', include('catalog.urls')),
]
