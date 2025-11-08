Du bist ein erfahrener Senior-Softwareentwickler und Architekt.
Bitte hilf mir, ein internes Hotel-Buchungssystem zu entwickeln.

Kontext

Das System wird nur intern im Hotel verwendet.

Alle Mitarbeiter greifen von mehreren PCs im lokalen Netzwerk darauf zu.

Es gibt einen lokalen Server, auf dem die Anwendung läuft.

Es soll eine Weboberfläche genutzt werden (Zugriff über Browser).

Gäste haben KEINEN direkten Zugang zu diesem System.

Fokus: einfach, robust, wartbar.

Ziel

Baue ein internes System mit folgenden Funktionen:

Authentication

Login für Mitarbeiter mit:

Mitarbeiter-ID (als Username)

Passwort

Nur eingeloggte Benutzer dürfen das System verwenden.

Rollen und Rechte:

z. B. Rezeption, Admin, Buchhaltung.

Rezeption darf Reservierungen anlegen / ändern.

Buchhaltung darf Rechnungen einsehen / erstellen.

Admin darf Benutzer verwalten.

Zimmerverwaltung

Zimmer anlegen/verwalten:

Zimmernummer

Kategorie (Einzel, Doppel, Apartment, etc.)

Preis pro Nacht

Status (aktiv/inaktiv)

Kundenverwaltung

Kunden speichern:

Name

Adresse

E-Mail

Telefonnummer

optionale Info (z. B. Firma)

Reservierungen

Reservierung anlegen:

Zu welchem Kunden

Zimmer

Anreise-Datum

Abreise-Datum

Anzahl Personen

optional: Notizen

Prüfen:

Zimmer darf nicht doppelt belegt werden im Zeitraum.

Übersicht:

Liste aller Reservierungen

Filter nach Datum, Zimmer, Status

Anzeige: welche Zimmer heute/belegt/frei sind

Rechnungen

Zu einer Reservierung eine Rechnung erzeugen:

Positionen (Übernachtungen, Zusatzleistungen)

Netto/Betrag, Steuer, Gesamtbetrag

Rechnungsnummer automatisch vergeben

Speichern in der Datenbank

PDF generieren, das gedruckt oder gespeichert werden kann.

Mehrbenutzerbetrieb

System muss sauber mit mehreren Benutzern gleichzeitig funktionieren.

Gemeinsame zentrale Datenbank.

Zugriff über Browser: z. B. http://hotelserver:8000 im lokalen Netz.

Technische Vorgaben

Verwende folgenden Stack (falls nicht anders angegeben):

Sprache: Python

Web-Framework: Django

Datenbank: PostgreSQL (alternativ MariaDB/MySQL, aber bitte Standard: PostgreSQL)

Frontend: Django Templates (HTML + CSS + etwas JavaScript), zunächst simpel

Auth: Django Authentication System (mit angepasstem Login auf Mitarbeiter-ID)

PDF-Erstellung: z. B. WeasyPrint oder reportlab (bitte konkrete Integration vorschlagen)

Deine Aufgabe

Erstelle eine klare, umsetzbare Schritt-für-Schritt-Anleitung und passenden Code.

Bitte liefere folgendes, strukturiert und vollständig:

1️⃣ Projekt-Setup

Erstelle Anleitung für:

Python venv

Installation von Django

Erstellung eines Projekts, z. B. hotel_system

Erstellung einer App, z. B. booking

Konfiguration von:

PostgreSQL-Verbindung in settings.py

Zeitzone & Sprache (z. B. Europe/Berlin, de)

2️⃣ Datenmodell (Django Models)

Definiere vollständige Models mit sinnvollen Feldern und Relationen:

Room (Zimmer)

Customer (Kunde)

Reservation

Invoice

optional: InvoiceItem

EmployeeProfile (Verknüpfung zu User, mit Mitarbeiter-ID/Feld falls nötig)

Achte auf:

unique wo sinnvoll (z. B. Zimmernummer, Mitarbeiter-ID)

Constraints gegen Doppelbelegung:

Eine Funktion oder Validierung, die verhindert, dass ein Zimmer im gleichen Zeitraum doppelt reserviert wird.

Gib vollständige models.py-Beispiele an.

3️⃣ Authentication & Mitarbeiter-Login

Konfiguration von Django Auth:

Mitarbeiter sollen sich mit username = Mitarbeiter-ID + Passwort anmelden.

Erstelle:

Login-View

Login-Template

Logout-Funktion

Schütze relevante Views mit @login_required.

Zeige Beispiel-URLs in urls.py.

4️⃣ Views & Templates

Erstelle Beispiel-Implementierungen für:

Dashboard-Seite:

Übersicht: „Heute anreisende Gäste“, „heute abreisende Gäste“, belegte/freie Zimmer.

Liste der Zimmer

Liste der Reservierungen

Formular: neue Reservierung anlegen

Auswahl Kunde + Zimmer + Datum

Validierung auf freie Zimmer

Formular: Kunden anlegen/bearbeiten

Seite: Rechnungen zu einer Reservierung anzeigen/erstellen

Benutze:

klassische Django Views oder Class-Based Views (z. B. ListView, CreateView, UpdateView).

einfache, aber saubere HTML-Templates (Bootstrap-Einsatz ist ok).

5️⃣ Rechnungslogik & PDF

Erkläre, wie aus einer Reservierung automatisch eine Rechnung erzeugt wird:

Anzahl Nächte = bis_datum - von_datum

Preis = Nächte * Zimmerpreis (plus optionale Leistungen)

Zeige ein Beispielmodel für Invoice und InvoiceItem.

Implementiere eine View, die:

eine Rechnung erstellt

ein PDF generiert

Gib Beispielcode für die Integration mit WeasyPrint ODER reportlab.

6️⃣ Rechte & Rollen

Nutze Django Permissions:

z. B. can_manage_reservations, can_manage_invoices.

Zeige, wie man:

Rezeption bestimmte Rechte gibt

Admin mehr Rechte

In den Views prüfen:

Nur Benutzer mit passenden Rechten dürfen bestimmte Aktionen ausführen.

7️⃣ Admin-Interface

Aktiviere Django Admin.

Registriere Models:

Room, Customer, Reservation, Invoice

Konfiguriere sinnvolle Listenansichten und Filter im Admin.

8️⃣ Deployment auf lokalem Server

Gib eine Schritt-für-Schritt-Anleitung:

Projekt in Produktionsmodus auf dem lokalen Server:

DEBUG = False

statische Dateien sammeln

Nutzung von:

gunicorn oder uwsgi

plus nginx oder Apache als Reverse Proxy

Erreichbar im LAN:

z. B. http://hotelserver/

Kurze Hinweise zu:

Backup von Datenbank

Erstellen von Admin-Benutzern

Erstellen der ersten Mitarbeiter-Accounts

9️⃣ Tests

Erstelle Beispiel-Unit-Tests:

für die Reservierungslogik (keine Doppelbuchung)

für Login/Protected Views

Format

Antworte strukturiert.

Nutze Codeblöcke für Python/Django-Beispiele.

Jede Phase soll so konkret sein, dass ich sie 1:1 im Projekt umsetzen kann.

Falls Alternativen sinnvoll sind, kurz erwähnen, aber bitte immer eine klare Empfehlung geben.