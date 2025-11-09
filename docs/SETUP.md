# Projektstart & Grundkonfiguration

## 1. Frische Datenbank anlegen

1. Server/Tasks stoppen.
2. db.sqlite3 im Projektstamm löschen (oder sichern).
3. Migrationen neu aufbauen:
   `ash
   python manage.py migrate
   `
4. (Optional) Demo-/Stammdaten importieren, falls vorhanden.

## 2. Benutzer & Rollen

1. Superuser erzeugen:
   `ash
   python manage.py createsuperuser
   `
2. Standardrollen setzen:
   `ash
   python manage.py bootstrap_roles
   `
3. Normale Mitarbeiter im Admin anlegen und den Gruppen (Rezeption, Buchhaltung, Admin) zuordnen.

## 3. Server starten

`ash
python tasks.py serve          # entspricht manage.py runserver 0.0.0.0:8000
`
Alternativ:
`ash
python manage.py runserver
`

## 4. Tests & Qualität

`ash
python tasks.py test          # führt Pytest aus und erzeugt reports/unit-test-report.html
`

## 5. Rechnungen

- Reservierung öffnen → „Rechnung erstellen“: erzeugt Datensatz + PDF in media/invoices/.
- PDF jederzeit über „Rechnung ansehen“ bzw. /invoices/<id>/pdf/ abrufbar.

## 6. Hinweise

- Nach DB-Reset Medienordner prüfen (alte PDFs entfernen, falls nicht mehr passend).
- Roles/bootstrap erneut ausführen, damit das Dashboard funktioniert.
- Für Produktion zusätzlich Deployment-Guidelines (Gunicorn/Nginx, Backups) beachten.
