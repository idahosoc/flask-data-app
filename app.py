"""Ma'lumotlarni qayta ishlovchi veb-ilova (Flask)."""
import json
import os
import uuid
from datetime import datetime

from flask import (Flask, abort, flash, jsonify, redirect, render_template,
                   request, send_file, url_for)

import processing as P

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
# Vercel'da faqat /tmp papkasiga yozish mumkin
UPLOAD_DIR = ("/tmp/uploads" if os.environ.get("VERCEL")
              else os.path.join(BASE_DIR, "uploads"))
ALLOWED = {".csv", ".xlsx", ".xls", ".txt"}
PER_PAGE = 15


def create_app(upload_dir=UPLOAD_DIR):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-kalit-ozgartiring")
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB
    app.config["UPLOAD_DIR"] = upload_dir
    os.makedirs(upload_dir, exist_ok=True)

    # ---------- yordamchi funksiyalar ----------
    def meta_path(ds_id):
        return os.path.join(app.config["UPLOAD_DIR"], f"{ds_id}.json")

    def data_path(ds_id):
        return os.path.join(app.config["UPLOAD_DIR"], f"{ds_id}.csv")

    def load_meta(ds_id):
        if not ds_id.isalnum() or not os.path.exists(meta_path(ds_id)):
            abort(404)
        with open(meta_path(ds_id), encoding="utf-8") as f:
            return json.load(f)

    def save_dataset(df, name):
        ds_id = uuid.uuid4().hex[:10]
        df.to_csv(data_path(ds_id), index=False, encoding="utf-8-sig")
        meta = {"id": ds_id, "name": name, "rows": len(df), "cols": df.shape[1],
                "created": datetime.now().strftime("%Y-%m-%d %H:%M")}
        with open(meta_path(ds_id), "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False)
        return ds_id

    def load_df(ds_id):
        load_meta(ds_id)
        return P.read_table(data_path(ds_id))

    def all_datasets():
        items = []
        for fn in os.listdir(app.config["UPLOAD_DIR"]):
            if fn.endswith(".json"):
                with open(os.path.join(app.config["UPLOAD_DIR"], fn), encoding="utf-8") as f:
                    items.append(json.load(f))
        return sorted(items, key=lambda m: m["created"], reverse=True)

    # ---------- sahifalar ----------
    @app.route("/")
    def index():
        return render_template("index.html", datasets=all_datasets())

    @app.route("/upload", methods=["POST"])
    def upload():
        f = request.files.get("file")
        if not f or not f.filename:
            flash("Fayl tanlanmadi.", "error")
            return redirect(url_for("index"))
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in ALLOWED:
            flash("Faqat CSV yoki Excel (.xlsx) fayllar qabul qilinadi.", "error")
            return redirect(url_for("index"))
        tmp = os.path.join(app.config["UPLOAD_DIR"], "tmp_" + uuid.uuid4().hex + ext)
        f.save(tmp)
        try:
            df = P.read_table(tmp)
            if df.empty:
                raise ValueError("Fayl bo'sh")
        except Exception as e:
            flash(f"Faylni o'qib bo'lmadi: {e}", "error")
            return redirect(url_for("index"))
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        ds_id = save_dataset(df, f.filename)
        flash("Fayl muvaffaqiyatli yuklandi.", "ok")
        return redirect(url_for("dataset", ds_id=ds_id))

    @app.route("/dataset/<ds_id>")
    def dataset(ds_id):
        meta = load_meta(ds_id)
        df = load_df(ds_id)
        q = request.args.get("q", "").strip()
        sort = request.args.get("sort", "")
        order = request.args.get("order", "asc")
        page = max(request.args.get("page", 1, type=int), 1)
        view = P.search_sort(df, q, sort, order)
        total = len(view)
        pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
        page = min(page, pages)
        chunk = view.iloc[(page - 1) * PER_PAGE: page * PER_PAGE]
        rows = chunk.where(chunk.notna(), "").values.tolist()
        return render_template(
            "dataset.html", meta=meta, summary=P.summary(df), columns=list(df.columns),
            rows=rows, q=q, sort=sort, order=order, page=page, pages=pages,
            total=total, numeric=P.numeric_columns(df), funcs=P.FUNCS)

    @app.route("/dataset/<ds_id>/process", methods=["POST"])
    def process(ds_id):
        meta = load_meta(ds_id)
        df = load_df(ds_id)
        new = P.clean(
            df,
            drop_duplicates="drop_duplicates" in request.form,
            drop_na="drop_na" in request.form,
            fill_method=request.form.get("fill_method", ""),
            strip_text="strip_text" in request.form,
        )
        new_id = save_dataset(new, "tozalangan_" + meta["name"])
        flash(f"Qayta ishlandi: {len(df)} → {len(new)} qator.", "ok")
        return redirect(url_for("dataset", ds_id=new_id))

    @app.route("/dataset/<ds_id>/download")
    def download(ds_id):
        meta = load_meta(ds_id)
        name = os.path.splitext(meta["name"])[0] + "_processed.csv"
        return send_file(data_path(ds_id), as_attachment=True, download_name=name)

    @app.route("/dataset/<ds_id>/delete", methods=["POST"])
    def delete(ds_id):
        load_meta(ds_id)
        for p in (data_path(ds_id), meta_path(ds_id)):
            if os.path.exists(p):
                os.remove(p)
        flash("Ma'lumotlar to'plami o'chirildi.", "ok")
        return redirect(url_for("index"))

    # ---------- JSON API ----------
    @app.route("/api/dataset/<ds_id>/summary")
    def api_summary(ds_id):
        return jsonify(P.summary(load_df(ds_id)))

    @app.route("/api/dataset/<ds_id>/aggregate")
    def api_aggregate(ds_id):
        df = load_df(ds_id)
        try:
            data = P.group_agg(df, request.args.get("by", ""),
                               request.args.get("col", ""), request.args.get("func", "count"))
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        return jsonify(data)

    @app.context_processor
    def inject_css():
        # CSS sahifa ichiga joylanadi (serverless muhitda static fayllar muammosini oldini oladi)
        with open(os.path.join(BASE_DIR, "static", "style.css"), encoding="utf-8") as f:
            return {"css": f.read()}

    @app.errorhandler(404)
    def not_found(_):
        return render_template("index.html", datasets=all_datasets(), notfound=True), 404

    @app.errorhandler(413)
    def too_large(_):
        flash("Fayl hajmi 10 MB dan oshmasligi kerak.", "error")
        return redirect(url_for("index"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
