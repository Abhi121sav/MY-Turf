from django.db import models
from django.contrib.auth.hashers import make_password


class reg_table(models.Model):
    name = models.CharField(max_length=25)
    mob = models.CharField(max_length=15)
    eml = models.EmailField(unique=True)
    password = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.name} ({self.eml})"

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    class Meta:
        verbose_name = "Registered User"
        verbose_name_plural = "Registered Users"


# Predefined time slots available for booking
TIME_SLOTS = [
    ('06:00', '6:00 AM'),
    ('07:00', '7:00 AM'),
    ('08:00', '8:00 AM'),
    ('09:00', '9:00 AM'),
    ('10:00', '10:00 AM'),
    ('11:00', '11:00 AM'),
    ('12:00', '12:00 PM'),
    ('13:00', '1:00 PM'),
    ('14:00', '2:00 PM'),
    ('15:00', '3:00 PM'),
    ('16:00', '4:00 PM'),
    ('17:00', '5:00 PM'),
    ('18:00', '6:00 PM'),
    ('19:00', '7:00 PM'),
    ('20:00', '8:00 PM'),
    ('21:00', '9:00 PM'),
    ('22:00', '10:00 PM'),
]

TURF_TYPES = [
    ('Cricket', 'Cricket'),
    ('Football', 'Football'),
    ('Hockey', 'Hockey'),
]

DURATION_CHOICES = [
    ('1 Hour', '1 Hour'),
    ('2 Hours', '2 Hours'),
    ('3 Hours', '3 Hours'),
    ('Half Day', 'Half Day'),
    ('Full Day', 'Full Day'),
]


class turftable(models.Model):
    name = models.CharField(max_length=50)
    email = models.EmailField()
    phone = models.CharField(max_length=15)
    booking_date = models.DateField()
    start_time = models.CharField(max_length=10, choices=TIME_SLOTS)
    turf_type = models.CharField(max_length=30, choices=TURF_TYPES)
    duration_hours = models.CharField(max_length=30, choices=DURATION_CHOICES)
    booked_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    def __str__(self):
        return f"{self.name} - {self.turf_type} on {self.booking_date} at {self.start_time}"

    class Meta:
        verbose_name = "Turf Booking"
        verbose_name_plural = "Turf Bookings"
        ordering = ['-booking_date', '-start_time']
        # One booking per slot per turf type per date
        unique_together = [['booking_date', 'start_time', 'turf_type']]
