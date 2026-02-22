from django.urls import path
from . import views

urlpatterns = [
    path('', views.search, name='search'),
    path('data/', views.data, name='data'),
    path('fetch-data/', views.fetch_data, name='fetch-data'),
]