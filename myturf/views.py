from django.contrib import messages
from django.conf import settings
from django.shortcuts import redirect, render
from django.http import JsonResponse, HttpResponse
from .models import reg_table, turftable, TIME_SLOTS, TURF_TYPES, DURATION_CHOICES
from django.contrib.auth.hashers import make_password, check_password
from django.core.mail import send_mail
import datetime
import io

# ─── Helpers ───────────────────────────────────────────────────────────────────

def login_required_custom(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.session.get('user_id'):
            messages.error(request, "Please log in to continue.")
            return redirect('/log')
        return view_func(request, *args, **kwargs)
    return wrapper


def get_available_dates():
    """Return next 30 days as a list of date strings."""
    today = datetime.date.today()
    return [(today + datetime.timedelta(days=i)).strftime('%Y-%m-%d') for i in range(0, 30)]


def get_slot_status(date, turf_type):
    """Return list of slots with availability for a given date and turf type."""
    booked_times = set(
        turftable.objects.filter(booking_date=date, turf_type=turf_type)
        .values_list('start_time', flat=True)
    )
    slots = []
    for value, label in TIME_SLOTS:
        slots.append({
            'value': value,
            'label': label,
            'available': value not in booked_times,
        })
    return slots


# ─── Public Views ───────────────────────────────────────────────────────────────

def index(request):
    return render(request, "index.html")


def reg(request):
    if request.method == 'POST':
        n = request.POST.get('fn', '').strip()
        p = request.POST.get('mb', '').strip()
        em = request.POST.get('em', '').strip()
        ps = request.POST.get('ps', '')

        if reg_table.objects.filter(eml=em).exists():
            messages.error(request, "An account with this email already exists.")
            return render(request, "reg.html")

        reg_table.objects.create(name=n, mob=p, eml=em, password=make_password(ps))

        try:
            send_mail(
                subject='Welcome to MY TURF!',
                message=f'Hi {n},\n\nThank you for registering with MY TURF!\n\nBest Regards,\nMY-TURF Team',
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[em],
                fail_silently=True,
            )
        except Exception:
            pass

        messages.success(request, "Registration successful! Please log in.")
        return redirect('/log')
    return render(request, "reg.html")


def login(request):
    if request.method == "POST":
        e = request.POST.get('em', '').strip()
        p = request.POST.get('pd', '')
        try:
            user = reg_table.objects.get(eml=e)
            if check_password(p, user.password):
                request.session['user_id'] = user.id
                request.session['user_name'] = user.name
                request.session['user_email'] = user.eml
                return redirect('/home')
            else:
                messages.error(request, "Invalid email or password.")
        except reg_table.DoesNotExist:
            messages.error(request, "Invalid email or password.")
        return render(request, "login.html")
    return render(request, "login.html")


def logout(request):
    request.session.flush()
    messages.success(request, "You have been logged out.")
    return redirect('/')


# ─── Protected Views ────────────────────────────────────────────────────────────

@login_required_custom
def home(request):
    import datetime
    user_id = request.session.get('user_id')
    user = reg_table.objects.filter(id=user_id).first()
    today = datetime.date.today()
    total_bookings = turftable.objects.count()
    upcoming_bookings = turftable.objects.filter(booking_date__gte=today).count()
    recent_bookings = turftable.objects.order_by('-booked_at')[:5]
    return render(request, "home.html", {
        'user': user,
        'total_bookings': total_bookings,
        'upcoming_bookings': upcoming_bookings,
        'recent_bookings': recent_bookings,
    })


@login_required_custom
def aboutus(request):
    return render(request, "aboutus.html")


@login_required_custom
def cricket(request):
    return render(request, "cricket.html")


@login_required_custom
def football(request):
    return render(request, "football.html")


@login_required_custom
def hockey(request):
    return render(request, "hockey.html")


# ─── Slot Availability API ──────────────────────────────────────────────────────

@login_required_custom
def check_slots(request):
    """AJAX endpoint: returns slot availability for a date + turf type."""
    date = request.GET.get('date')
    turf_type = request.GET.get('turf_type')
    if not date or not turf_type:
        return JsonResponse({'error': 'Missing parameters'}, status=400)
    slots = get_slot_status(date, turf_type)
    return JsonResponse({'slots': slots})


# ─── Booking ────────────────────────────────────────────────────────────────────

@login_required_custom
def book(request):
    available_dates = get_available_dates()
    turf_types = TURF_TYPES
    duration_choices = DURATION_CHOICES

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        booking_date = request.POST.get('booking_date')
        start_time = request.POST.get('start_time')
        turf_type = request.POST.get('turf_type')
        duration_hours = request.POST.get('duration_hours')

        # Double-check slot availability before saving
        if turftable.objects.filter(booking_date=booking_date, start_time=start_time, turf_type=turf_type).exists():
            messages.error(request, f"Sorry! The {start_time} slot for {turf_type} on {booking_date} is already booked. Please choose another slot.")
            return render(request, "book.html", {
                'available_dates': available_dates,
                'turf_types': turf_types,
                'duration_choices': duration_choices,
            })

        obj = turftable.objects.create(
            name=name, email=email, phone=phone,
            booking_date=booking_date, start_time=start_time,
            turf_type=turf_type, duration_hours=duration_hours,
        )

        # Format time for display
        time_label = dict(TIME_SLOTS).get(start_time, start_time)

        try:
            send_mail(
                subject='Booking Confirmed – MY TURF',
                message=(
                    f'Hi {name},\n\nYour booking is confirmed!\n\n'
                    f'Sport      : {turf_type}\n'
                    f'Date       : {booking_date}\n'
                    f'Time       : {time_label}\n'
                    f'Duration   : {duration_hours}\n'
                    f'Booking ID : TRF-{obj.id:04d}\n\n'
                    f'See you on the turf!\n\nMY-TURF Team'
                ),
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[email],
                fail_silently=True,
            )
        except Exception:
            pass

        messages.success(request, f"Booking confirmed! Your Booking ID is TRF-{obj.id:04d}.")
        return redirect(f'/booking/{obj.id}')

    return render(request, "book.html", {
        'available_dates': available_dates,
        'turf_types': turf_types,
        'duration_choices': duration_choices,
    })


# ─── Details & Delete ───────────────────────────────────────────────────────────

@login_required_custom
def details(request):
    obj = turftable.objects.all()
    return render(request, "details.html", {"data": obj})


@login_required_custom
def delete(request):
    idno = request.GET.get('idn')
    turftable.objects.filter(id=idno).delete()
    messages.success(request, "Booking deleted successfully.")
    return redirect("/details")


# ─── Messaging ──────────────────────────────────────────────────────────────────

@login_required_custom
def message(request):
    if request.method == 'POST':
        to = request.POST.get('to', '').strip()
        sb = request.POST.get('sb', '').strip()
        msg = request.POST.get('msg', '').strip()
        try:
            send_mail(
    subject=f"Contact Form: {sb}",
    message=f"From: {to}\n\n{msg}",
    from_email=settings.EMAIL_HOST_USER,
    recipient_list=['a4abhinav2u@gmail.com'],  # ← always sends to YOU
    fail_silently=False)
            messages.success(request, "Email sent successfully!")
        except Exception as e:
            messages.error(request, f"Failed to send email: {e}")
        return redirect("/message")
    return render(request, "mail.html")


@login_required_custom
def send_update_email(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        sports = request.POST.getlist("sports[]")
        frequency = request.POST.get("frequency", "")
        try:
            send_mail(
                subject="You're subscribed to MY TURF updates!",
                message=f"Hi {name},\n\nYou've subscribed to {frequency} updates for {', '.join(sports)}.\n\nMY-TURF Team",
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[email],
                fail_silently=True,
            )
        except Exception:
            pass
        messages.success(request, "Thank you! You are now subscribed to turf updates.")
        return redirect('/home')
    return redirect('/home')


# ─── PDF Receipt ────────────────────────────────────────────────────────────────

@login_required_custom
def download_receipt(request, booking_id):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER

    booking = turftable.objects.filter(id=booking_id).first()
    if not booking:
        messages.error(request, "Booking not found.")
        return redirect('/details')

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle('Title', parent=styles['Normal'],
                                  fontSize=26, textColor=colors.HexColor('#1e3d1e'),
                                  alignment=TA_CENTER, fontName='Helvetica-Bold', spaceAfter=20)
    sub_style = ParagraphStyle('Sub', parent=styles['Normal'],
                                fontSize=11, textColor=colors.grey,
                                alignment=TA_CENTER, spaceAfter=2)
    label_style = ParagraphStyle('Label', parent=styles['Normal'],
                                  fontSize=10, fontName='Helvetica-Bold')
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'],
                                   fontSize=9, textColor=colors.grey, alignment=TA_CENTER)

    time_label = dict(TIME_SLOTS).get(booking.start_time, booking.start_time)

    story.append(Paragraph("MY TURF", title_style))
    story.append(Paragraph("Booking Confirmation Receipt", sub_style))
    story.append(Paragraph(f"Receipt No: TRF-{booking.id:04d}", sub_style))
    story.append(Spacer(1, 0.3*cm))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#1e3d1e')))
    story.append(Spacer(1, 0.5*cm))

    data = [
        [Paragraph("Field", label_style), Paragraph("Details", label_style)],
        ["Booker Name",  booking.name or "—"],
        ["Email",        booking.email or "—"],
        ["Phone",        booking.phone or "—"],
        ["Sport / Turf", booking.turf_type or "—"],
        ["Booking Date", str(booking.booking_date) if booking.booking_date else "—"],
        ["Start Time",   time_label],
        ["Duration",     booking.duration_hours or "—"],
        ["Booking ID",   f"TRF-{booking.id:04d}"],
    ]

    table = Table(data, colWidths=[5*cm, 11*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND',     (0, 0), (-1, 0), colors.HexColor('#1e3d1e')),
        ('TEXTCOLOR',      (0, 0), (-1, 0), colors.white),
        ('FONTNAME',       (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE',       (0, 0), (-1, 0), 11),
        ('ALIGN',          (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN',         (0, 0), (-1, -1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#f0f7f0'), colors.white]),
        ('GRID',           (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
        ('PADDING',        (0, 0), (-1, -1), 8),
        ('FONTNAME',       (0, 1), (0, -1), 'Helvetica-Bold'),
    ]))

    story.append(table)
    story.append(Spacer(1, 0.8*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cccccc')))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("Thank you for booking with MY TURF!", footer_style))
    story.append(Paragraph("Please arrive 10 minutes before your slot.", footer_style))

    doc.build(story)
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="MyTurf_Receipt_TRF{booking.id:04d}.pdf"'
    return response


@login_required_custom
def receipt_page(request, booking_id):
    booking = turftable.objects.filter(id=booking_id).first()
    if not booking:
        return redirect('/details')
    time_label = dict(TIME_SLOTS).get(booking.start_time, booking.start_time)
    return render(request, 'receipt.html', {'booking': booking, 'time_label': time_label})
