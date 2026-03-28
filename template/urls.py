from django.contrib import admin
from django.urls import path, include # N'oubliez pas l'import de 'include'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('teste.urls')), # <-- C'EST CETTE LIGNE QUI CHANGE TOUT
    path('', include('gestion_stock.urls')),
]