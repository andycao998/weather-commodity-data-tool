from django.urls import path
from . import views
from .views import dashboard

urlpatterns = [
    path('', views.dashboard, name="dashboard"),
    path('<int:id>/delete/', views.delete_search, name="delete-search"),
    path('<int:id>/data/', views.data_page, name="data-page"),
    path('search/', views.search_page, name="search"),
    path('', views.landing, name='landing'),
]   