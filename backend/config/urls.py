from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('api/health/', lambda request: JsonResponse({'status': 'ok'})),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema')),
    path('api/auth/', include('apps.accounts.urls')),
    path('api/', include('apps.parts.urls')),
    path('api/', include('apps.claims.urls')),
    path('admin/', admin.site.urls),
]
