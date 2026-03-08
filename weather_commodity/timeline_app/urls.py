from django.urls import path
from . import views

urlpatterns = [
    path("timeline/", views.timeline, name="timeline"),
    path('<int:id>/delete/', views.delete_search, name="delete-search"),
]   