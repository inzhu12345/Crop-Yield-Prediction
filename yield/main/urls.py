from django.urls import path
from . import views

urlpatterns = [
    # Pages
    path("", views.index, name="index"),
    path("climate/", views.climate_view, name="climate"),
    path("yield-map/", views.yield_map_view, name="yield_map"),
    path("farmer/", views.farmer_view, name="farmer"),
    path("analytics/", views.analytics_view, name="analytics"),

    # API
    path("api/climate-map/", views.get_climate_map, name="climate_map"),
    path("api/yield-map/", views.get_yield_map, name="yield_map_api"),
    path("api/farmer-predict/", views.farmer_predict, name="farmer_predict"),
    path("api/climate-history/", views.get_climate_history, name="climate_history"),
    path("api/district-geojson/", views.district_geojson, name="district_geojson"),
    path("api/analytics/", views.analytics_api, name="analytics_api"),
    path("api/yield-region/", views.get_region_yield_map),
    
]