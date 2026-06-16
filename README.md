# ChitTrust Pro MVP

Fresh clean Django project for digital chit trust platform.

## Features
- Member / Organizer / Admin roles
- Register / Login / Logout
- Forgot password pages
- Organizer creates chit groups
- Member searches and applies to chits
- Organizer accepts/rejects applications
- Chat opens after accepted application
- Payment record tracking
- Member marks paid, organizer verifies payment
- Trust score field
- Complaints/help center
- Notifications
- Admin dashboard
- AI assistant placeholder
- Responsive UI

## Run

```cmd
cd ChitTrust_Pro_MVP
python -m venv env
env\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open: http://127.0.0.1:8000/

## Demo Login

Admin: admin / admin123  
Organizer: organizer1 / organizer123  
Member: member1 / member123
