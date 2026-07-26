# MY TURF – Turf Booking System

A Django-based turf booking web application.

## Setup

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

2. Configure environment variables:
   ```
   cp .env.example .env
   # Edit .env with your values
   ```

3. Run migrations:
   ```
   python manage.py makemigrations
   python manage.py migrate
   ```

4. Create admin user:
   ```
   python manage.py createsuperuser
   ```

5. Run the server:
   ```
   python manage.py runserver
   ```

## Security Notes
- Passwords are now hashed using Django's PBKDF2 algorithm
- All booking pages require login
- Sensitive config (email, secret key) should be set via environment variables
- Email app password: use Gmail App Passwords, NOT your real Gmail password
