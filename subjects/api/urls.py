from django.contrib import admin
from django.urls import path
from subjects.api.views import HelloView, QuestionView, WebhookView

urlpatterns = [
    path("subjects/", HelloView.as_view(), name="hello"),
    path("webhook/", WebhookView.as_view(), name="hello"),
    path("questions/", QuestionView.as_view(), name="questions"),
]
