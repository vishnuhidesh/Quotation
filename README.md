# Business Quotation Generator (Django)

Create, edit, duplicate and download business quotations as PDFs in the slate-navy
& warm-ivory "BUSINESS QUOTATION" letterhead style.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser   # this is your login
python manage.py runserver
```

Open http://127.0.0.1:8000/ and log in.

## Run with Docker

```bash
touch db.sqlite3                   # only if db.sqlite3 does not exist yet
docker compose up --build -d
```

Open http://127.0.0.1:8000/ and log in. Run the test suite inside the container with:

```bash
docker compose exec web python manage.py test
```

If this is a fresh database, create a login user with:

```bash
docker compose exec web python manage.py createsuperuser
```

## Using it

1. **Letterhead** (top menu): your name, tagline, address, phone, email, the small corner tab text
   (clear it to hide the tab) and the business name printed under the signature.
   Defaults are pre-filled with Hidesh NT's details.
2. **New quotation**: client name and address (one line per row), date, opening line, scope of work,
   materials list and cost lines (e.g. "Total material cost", "Total labour charge").
3. The ₹ amounts are formatted Indian-style (1,03,920) and the "Rupees … Only" wording is generated
   automatically. With two or more cost lines a "Total Quotation Amount" bar is added.
4. **Save & preview** shows the PDF; **Download PDF** saves it. **Duplicate** copies a quotation
   (new date, no reference no.) for a repeat client.

Long quotations flow onto extra pages automatically.

## Notes

- SQLite database (`db.sqlite3`), no other services needed. The Django admin is at `/admin/`.
- The whole app needs login. For anything beyond your own machine set a real secret key and turn
  debug off: `DJANGO_SECRET_KEY=... DJANGO_DEBUG=0 DJANGO_ALLOWED_HOSTS=yourdomain.com`.
- Poppins fonts (SIL Open Font License) are bundled in `quotations/static/quotations/fonts/` so the ₹ sign renders in both the web UI and PDFs.
- Run the tests with `python manage.py test`.

## Layout

```
quotation_project/    settings, urls
quotations/models.py  CompanyProfile, Quotation, MaterialItem, CostItem
quotations/pdf.py     PDF layout (ReportLab)
quotations/utils.py   Indian number format + amount in words
quotations/views.py   list / create / edit / preview / duplicate / delete
```
