from requests import RequestException
from datetime import datetime

from flask import Flask, Response, abort, flash, redirect, render_template, request

from bibtex import generate_text
from config import SECRET_KEY, TEST_ENV
from db_helper import reset_db
from doi import get_metadata
from references import (
    add_reference,
    delete_reference,
    get_a_reference,
    get_all_references,
    get_oldest_and_smallest_year,
    search_references,
    update_a_reference,
)

app = Flask(__name__)
app.secret_key = SECRET_KEY


def input_valid(data, reference_id=None):
    if data["type"] == "book":
        required_fields = ("key", "title", "author", "year")
    else:
        required_fields = ("key", "title", "author", "year", "journal")
    if any(not data.get(field, "").strip() for field in required_fields):
        flash("All fields are required.")
        return False

    if len(data["title"].strip()) > 200:
        flash("Title can't be more than 200 characters")
        return False

    if len(data.get("publisher", "").strip()) > 100:
        flash("Publisher can't be more than 100 characters")
        return False

    references = get_all_references()
    for reference in references:
        if (
            reference["id"] != reference_id
            and reference["citation_key"] == data["key"].strip()
        ):
            flash("This key already exists.")
            return False

    year = data["year"].strip()
    if year.startswith("-") and year[1:].isdecimal():
        flash("Year cannot be negative.")
        return False

    if not year.isdecimal() or len(year) > 4:
        flash("Year must be numbers and a maximum of 4 digits.")
        return False

    if int(year) > datetime.now().year:
        flash("Year cannot be in the future.")
        return False

    return True


def year_range(bounds):
    if bounds is None:
        return None, None
    oldest, newest = bounds
    year_from = request.args.get("year_from", oldest, type=int)
    year_to = request.args.get("year_to", newest, type=int)
    year_from = min(max(year_from, oldest), newest)
    year_to = min(max(year_to, oldest), newest)
    if year_from > year_to:
        year_from, year_to = year_to, year_from
    return year_from, year_to


@app.route("/")
def index():
    search = request.args.get("q", "").strip()
    current_year = datetime.now().year
    year_bounds = get_oldest_and_smallest_year() or (current_year, current_year)
    year_from, year_to = year_range(year_bounds)
    year_filtered = (year_from, year_to) != year_bounds

    if search or year_filtered:
        references = search_references(
            search,
            year_from if year_filtered else None,
            year_to if year_filtered else None,
        )
    else:
        references = get_all_references()

    return render_template(
        "index.html",
        references=references,
        count=len(references),
        search=search,
        year_bounds=year_bounds,
        year_from=year_from,
        year_to=year_to,
        filtered=bool(search) or year_filtered,
    )


@app.route("/new-reference")
def new_reference():
    return render_template("new_reference.html", values={})


@app.route("/new-article-reference")
def new_article_reference():
    return render_template("new_article_reference.html", values={})

@app.route("/fetch-doi", methods=["POST"])
def fetch_doi():
    doi = request.form
    data = {}
    try:
        data = get_metadata(doi["doi"])
    except RequestException:
        flash("Could not retrieve article metadata for that DOI.")
    except (KeyError, IndexError, TypeError, ValueError):
        flash("The DOI response did not contain usable article metadata.")
    return render_template("new_article_reference.html", values=data)


@app.route("/create-reference", methods=["POST"])
def create_reference():
    data = request.form

    if data["type"].strip() == "book":
        if not input_valid(data):
            return render_template("new_reference.html", values=data)

        add_reference(
            data["key"].strip(),
            "book",
            data["title"].strip(),
            data["year"].strip(),
            data["author"].strip(),
            data.get("publisher", "").strip() or None,
        )

    elif data["type"].strip() == "article":
        if not input_valid(data):
            return render_template("new_article_reference.html", values=data)

        add_reference(
            data["key"].strip(),
            "article",
            data["title"].strip(),
            data["year"].strip(),
            data["author"].strip(),
            None,
            data["journal"].strip(),
            data.get("volume", "").strip() or None,
            data.get("number", "").strip() or None,
        )
    else:
        flash("incorrect reference type")
        return redirect("/")
    flash("Reference added successfully.")
    return redirect("/")


@app.route("/edit/<int:reference_id>", methods=["GET", "POST"])
def edit_reference(reference_id):
    reference = get_a_reference(reference_id)
    if not reference:
        abort(404)
    edit_page = "edit.html" if reference["cite_type"] == "book" else "edit_article.html"
    if request.method == "GET":
        return render_template(edit_page, reference=reference)

    data = request.form
    if not input_valid(data, reference_id):
        form_reference = dict(reference)
        form_reference.update(
            {
                "citation_key": data.get("key", ""),
                "cite_type": data.get("type", reference["cite_type"]),
                "title": data.get("title", ""),
                "author": data.get("author", ""),
                "year": data.get("year", ""),
                "publisher": data.get("publisher", ""),
                "journal": data.get("journal", ""),
                "volume": data.get("volume", ""),
                "number": data.get("number", ""),
            }
        )
        return render_template(edit_page, reference=form_reference)

    citation_key = data["key"].strip()
    cite_type = data["type"].strip()
    title = data["title"].strip()
    author = data["author"].strip()
    publisher = data.get("publisher", "").strip() or None
    journal = data.get("journal", "").strip() or None
    year = data["year"].strip()
    volume = data.get("volume", "").strip() or None
    number = data.get("number", "").strip() or None

    update_a_reference(
        reference_id,
        citation_key,
        cite_type,
        title,
        year,
        author,
        publisher,
        journal,
        volume,
        number,
    )
    flash("Reference updated successfully.")
    return redirect("/")


@app.route("/delete-reference/<int:reference_id>", methods=["POST"])
def delete_reference_route(reference_id):
    delete_reference(reference_id)
    return redirect("/")


@app.route("/bibtex_page")
def bibtex_page():
    references = get_all_references()
    return render_template("bibtex_file.html", references=references)


def get_selected_references():
    references = get_all_references()
    if request.method == "GET":
        return references

    selected_ids = set(request.form.getlist("reference_ids"))
    return [
        reference for reference in references if str(reference["id"]) in selected_ids
    ]


@app.route("/preview_bibtex", methods=["GET", "POST"])
def preview_bibtex():
    references = get_selected_references()
    return render_template(
        "bibtex_preview.html",
        references=references,
        bibtex_text=generate_text(references),
    )


@app.route("/download-bibtex", methods=["GET", "POST"])
def download_bibtex():
    references = get_selected_references()
    bibtex_text = generate_text(references)

    return Response(
        bibtex_text,
        mimetype="application/x-bibtex",
        headers={"Content-Disposition": 'attachment; filename="references.bib"'},
    )


if TEST_ENV:

    @app.route("/reset-db")
    def reset_database():
        reset_db()
        return "Database reset"
