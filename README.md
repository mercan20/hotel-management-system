# Hotel Booking System

Interne Django-Anwendung für Hotelmitarbeiter.

## Projekt-Tasks

Zum Starten der wichtigsten Workflows steht `tasks.py` bereit. Immer aus dem Projektstamm aufrufen (idealerweise via `.venv`):

```bash
python tasks.py serve        # startet den Django-Server unter 0.0.0.0:8000
python tasks.py test         # führt Pytest aus und erzeugt einen HTML-Report
```

### Pytest & HTML-Report

Pytest ist vorkonfiguriert (`pytest.ini`) und nutzt `pytest-html`, um bei jedem Lauf automatisch `reports/unit-test-report.html` zu erzeugen. Zusätzliche Argumente können an `tasks.py test -- <args>` weitergegeben werden.
