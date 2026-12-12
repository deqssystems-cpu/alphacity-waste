# Alphacity Waste Collection (Django + HTMX + Tailwind)

## Run
    python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

## First steps
1. Open /admin/, edit your superuser and set Role = ADMIN.
2. Log in at /login/ -> Operations dashboard (/dashboard/collections/).
3. Register clients at /dashboard/clients/register/, then press "Generate schedule".
4. For a client portal login: in /admin/ create a user with Role = CLIENT and link it
   to the client via the "User" field on the ClientProfile.

## Structure
core/models.py   database tables      core/views.py   page logic + HTMX endpoints
core/forms.py    forms + validation   core/urls.py    routes
core/templates/core/   pages;  partials/ = snippets HTMX swaps in
