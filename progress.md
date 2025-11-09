## Aktueller Stand

- Django-Projekt inkl. Core-App, Auth (Login/Logout, staff-only), Rollen via bootstrap_roles.
- Datenmodell: Room, Customer, Reservation (inkl. Status & Blocking), Invoice/InvoiceItem (mit PDF-FileField) + Admin.
- Dashboard: Monats-/Wochenübersicht, Tagesverfügbarkeiten, Reservierungsblöcke, Kundenbuch, Reservierungsformular, Modaldialoge (Check-in, Rechnungslink/-erstellung).
- CRUD-Views für Zimmer, Kunden, Reservierungen + Navigation & Berechtigungen.
- Rechnungsworkflow: Service zum Erzeugen von Rechnungen aus Reservierungen, automatische Positionen, PDF-Generierung via ReportLab, Listen-/Detailansichten, Buttons in Dashboard & Reservierungslisten.
- Tests: Auth, Dashboard, CRUD, Rechnungsservices/Views, Management-Command; pytest mit HTML-Report; tasks.py Runner; VSCode Tasks.
- Tooling/Dokumentation: README, requirements, pytest.ini, progress.md u. a.

## Offene Punkte

- Rechnungsfunktionen erweitern (manuelle Positionen hinzufügen/löschen, Statuswechsel-UI, automatisches Versenden) und evtl. CSV/DATEV-Export.
- Check-in/out-Workflow vertiefen (Check-in-Form, Gästedaten, Signatur & revisionssichere Ablage).
- Weitere Fachdatenansichten/KPIs (z. B. Zimmerkategorien, Auslastung, Suche nach Zeitraum).
- Deployment-/Betriebs-Doku (Gunicorn/Nginx, Backups, Rechtekonzept, initiale Benutzeranlage) gem. Todo.
- Zusätzliche Tests: PDF/Invoice Edge Cases, Integrations-/E2E-Tests, Doppelbuchungsservice, Performance.
- Planung für revisionssichere Archivierung (WORM, Audit-Logs) falls digitale Meldescheine implementiert werden.
