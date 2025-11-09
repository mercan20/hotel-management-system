# Rechnungsnummern anpassen

## Standardverhalten

- Implementierung: `core/models.py`, Methode `Invoice.generate_number()`.
- Logik:
  1. `prefix = timezone.now().strftime("%Y%m")` → z. B. `202511`.
  2. Suche die letzte Nummer mit diesem Prefix (`Invoice.objects.filter(number__startswith=prefix)` … `order_by("-number")`).
  3. Erhöhe die laufende Nummer (`running = int(latest.split("-")[-1]) + 1`), standardmäßig 4-stellig mit führenden Nullen.
  4. Ergebnisformat: `YYYYMM-####`, z. B. `202511-0001`.
- `Invoice.save()` ruft `generate_number()` automatisch auf, wenn `self.number` noch leer ist.

## Anpassung / eigenes Schema

1. Öffne `core/models.py` und passe `generate_number()` an.
2. Beispiele:
   - **Hotel-Kürzel + Jahr**:
     ```python
     prefix = f"HTL-{timezone.now():%Y}"
     running = Invoice.objects.filter(number__startswith=prefix).count() + 1
     return f"{prefix}-{running:05d}"
     ```
   - **Reservation-ID** verwenden:
     ```python
     return f"RES{self.reservation_id:06d}"
     ```
3. Achte auf Eindeutigkeit: Kombiniere Datum, Hotelcode oder Datenbank-ID, sodass keine Kollision entsteht. Die `number`-Spalte ist `unique=True` – bei Dupplikaten schlägt das Speichern fehl.
4. Tests anpassen:
   - Füge in `core/tests/test_invoices.py` einen Test hinzu, der das neue Format erwartet.
5. Bereits bestehende Rechnungen behalten ihre Nummern. Wenn du Altdaten umstellen möchtest, musst du sie manuell migrieren (z. B. via Management-Command).

## Hinweise

- Bei parallelen Schreibvorgängen kann es zu Kollisionen kommen, wenn der Algorithmus nur auf Zählung basiert. Falls nötig, sichere die Generierung per Datenbank-Transaktion oder nutze Sequenzen (z. B. PostgreSQL).
- Prüfe nach Änderungen, ob die Nummer nur zulässige Zeichen für Dateinamen enthält (wegen PDF-Speicherung).
