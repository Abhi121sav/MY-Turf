from django.urls import path
from . import views

urlpatterns = [
    path('', views.index),
    path('reg', views.reg),
    path('log', views.login),
    path('logout', views.logout),
    path('home', views.home),
    path('about', views.aboutus),
    path('cricket', views.cricket),
    path('football', views.football),
    path('hockey', views.hockey),
    path('book', views.book),
    path('details', views.details),
    path('delete', views.delete),
    path('message', views.message),
    path('send_update_email', views.send_update_email, name='send_update_email'),
    path('check_slots', views.check_slots, name='check_slots'),
    path('booking/<int:booking_id>', views.receipt_page, name='receipt_page'),
    path('receipt/<int:booking_id>', views.download_receipt, name='download_receipt'),
]
