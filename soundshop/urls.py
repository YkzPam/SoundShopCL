from django.urls import include, path

urlpatterns = [
    path("api/v0/", include("api_v0.urls")),
    path("api/v1/", include("api_v1.urls")),
    path("", include("core.urls")),
]
