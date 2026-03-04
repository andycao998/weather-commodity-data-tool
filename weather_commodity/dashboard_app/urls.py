from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name="dashboard"),
    path('<int:id>/delete/', views.delete_search, name="delete-search"),
]   