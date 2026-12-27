from django.urls import path

from dashboard.views import DashboardView, GlobalSearchView

urlpatterns = [
    path('', DashboardView.as_view(), name='dashboard'),
    path('search/', GlobalSearchView.as_view(), name='global-search'),
]
