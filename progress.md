## Aktueller Stand

- Django-Projekt inkl. Core-App, Auth (Login/Logout, staff-only), Rollen via bootstrap_roles.
- Datenmodell: Room, Customer, Reservation (mit Blocking-Logik), Invoice, InvoiceItem + Admin-Registrierung.
- Dashboard: Monats-/Wochenübersicht, Tagesverfügbarkeiten, Zimmerkalender mit Reservierungsblöcken, Kundenbuch, Reservierungsformular (inkl. Kunden-Anlage, Statuswahl), Modaldetails mit Rechnungslink.
- Tests: Auth, Dashboard (Segmente & Verfügbarkeiten), Management-Command, Formularlogik; pytest+HTML-Report; tasks.py-Runner; VSCode Tasks.
- Tooling/Dokumentation: README mit Task-Anleitung, requirements + venv, .gitignore, pytest.ini, conftest.py.

## Offene Punkte

- CRUD-Views/Listen für Zimmer, Kunden, Reservierungen (außer Dashboard) sowie Suche/Filter.
- Rechnungs-Workflow im UI: Erstellung, Anzeige, PDF-Generierung (WeasyPrint/ReportLab-Integration), Rechnungsstatusverwaltung.
- Check-in/out-Ablauf direkt im Dashboard (Statuswechsel, Meldeschein). Signaturerfassung/Archivlogik offen.
- Erweiterte Rechteprüfungen & separate Sichten für Rollen (Buchhaltung/Admin).
- Deployment-Guides (Gunicorn/Nginx, Backups, Erstkonfiguration) gemäß Todo.md.
- Tests für Rechnungen, PDF-Export, Doppelbuchungslogik mit Services, evtl. End-to-End-/Integrationstests.
- Revisionssichere Archivierung/Backup-Konzept, wenn digitale Meldescheine eingebaut werden.

