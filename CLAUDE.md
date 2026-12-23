# Working on this repo

Website of the Fair Trade House of Iran (خانه تجارت عادلانه ایران). Django 5.2 + Wagtail 7.4 (both LTS), Persian first (RTL) with English.
The plan and requirements are in the project's plan document; the governance document (`سند ارکان`, v2, Mehr 1405) defines membership rules and bodies.

## Conventions

- **Everything the organisation might change is editable in the admin panel.** Never hard-code fees, deadlines, bank details, logos, contact info, member data or form questions. Add a field to `core.models.MembershipSettings` / `SiteSettings`, or a model/page, instead.
- **Bilingual content:**
  - Wagtail pages: one page tree per locale (`/fa/…`, `/en/…`), linked as translations. Create English pages with `copy_for_translation`.
  - Plain Django models (members, products, …): store Persian in `field` and English in `field_en`, inherit `core.models.BilingualMixin`, and render with `{% tr obj "field" %}`. In English listings, hide items whose `name_en` is empty.
- **UI text in templates:** use `{% if IS_EN %}English{% else %}فارسی{% endif %}` (context processor `core.context_processors.site_context` provides `LANG`, `IS_EN`, `DIR`).
- **Admin labels** (verbose_name, panel headings, help_text) are in Persian.
- **Admin panel for volunteers:** the admin's look (font, brand colours, logo) is `fairtrade/static/css/admin.css` and `core/templates/wagtailadmin/`; the main-menu and settings-menu order, hidden technical items, dashboard shortcuts and the Persian guide (`/admin/guide/`) are in `core/wagtail_hooks.py` and `core/admin_views.py`. Put a new admin listing in an existing menu group (`عضویت`, `اعضا`, `فروشگاه`, …), give a new top-level item a `menu_name` and a place in `MAIN_MENU_ORDER`, and mention new daily tasks in the guide.
- **Users and groups:** the user form (one page, each group with an explanation) and the role column of the user list are `core/users.py`. A new group goes in `seed_data.GROUPS` with one line in `GROUP_HELP`.
- **Persian first:** `core.locale.PersianFirstLocaleMiddleware` ignores the browser's Accept-Language (most computers in Iran ask for English): the admin is Persian unless the user picks English in «حساب کاربری», and an address without `/fa/` or `/en/` opens in Persian. On Persian pages the `FtFaDigits` font (both CSS files) draws 0-9 as ۰-۹; mark values that are Latin by nature (codes, Sheba, phone, e-mail, URL) with `dir="ltr"` so they keep Latin digits. In admin listings show rial fields with `core.admin_columns.MoneyColumn`. Write "→" for a back link in Persian.
- **Admin translations:** `locale/fa/LC_MESSAGES/*.po` complete Wagtail's Persian; after editing, run `python manage.py build_translations` and commit the `.mo` too (see `locale/README.md`).
- **Upgrades:** stay on Django and Wagtail LTS releases (`WAGTAIL_ENABLE_UPDATE_CHECK = "lts"`).
- **CSS:** one file for the site, `fairtrade/static/css/fairtrade.css` (the admin has its own theme, `admin.css`). Use the existing tokens (`--gold`, `--navy`, `--brown`, …) and logical properties (`margin-inline-start`, not `margin-left`) so RTL and LTR both work. Reuse `.section`, `.page-header`, `.grid`, `.card`, `.btn`, `.form`.
- **Private files** (application documents, receipts) go to `settings.PRIVATE_MEDIA_ROOT` through a storage of their own and are served only by a staff-checked view, never from `MEDIA_ROOT`.
- **Access levels** use the groups and document collections created by `seed_content` (see `home/management/commands/seed_data.py`).
- **PDF guides** (`docs/guides/`, admin and user): when a change alters what a volunteer or member sees or does, update the text in `admin.html` / `user.html` and run `bash docs/guides/make.sh` to retake the screenshots and rebuild both PDFs.
- **Texts live in the content package, not in code:** pages, founding members, form questions, e-mail/SMS texts and text settings are YAML files in `content/` (see `content/README-fa.md`), loaded by `seed_content` (missing items only, idempotent) and `import_content --update` (replaces texts). A new page type, setting or member field the package should fill needs a line in `home/content_package.py` / `home/content_import.py`; the text itself goes in `content/`.
- **Former founding members:** the Foundation for Entrepreneurship Development of Women and Youth (بنیاد توسعه کارآفرینی زنان و جوانان) is no longer a founding member. Never list it as one; it is under `withdrawn` in `content/members.yaml` and in `content/checks.yaml`.

## Checks before pushing

```bash
export DJANGO_SETTINGS_MODULE=fairtrade.settings.dev
python manage.py makemigrations --check --dry-run
python manage.py test
```

Look at changed pages in both `/fa/` and `/en/`, at desktop and phone width.
