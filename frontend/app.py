import os
from datetime import date
from decimal import Decimal, InvalidOperation

import requests
from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)
API = os.getenv("API_URL", "http://127.0.0.1:8000")
VERSION = os.getenv("APP_VERSION", "dev")
POD = os.getenv("HOSTNAME", "local")


@app.context_processor
def version_info():
    return {"version": VERSION[:7], "pod": POD}


@app.template_filter("money")
def money(value):
    return f"₪{value / 100:,.2f}"


@app.route("/", methods=["GET", "POST"])
def dashboard():
    try:
        goal = Decimal(request.values.get("goal", "2000"))
        if (
            not goal.is_finite()
            or not 0 <= goal <= 1000000
            or goal * 100 != int(goal * 100)
        ):
            raise ValueError()
        if request.method == "POST":
            amount = Decimal(request.form["amount"])
            if (
                not amount.is_finite()
                or not 0 < amount <= 1000000
                or amount * 100 != int(amount * 100)
            ):
                raise ValueError()
            payload = {
                "description": request.form["description"],
                "amount_agorot": int(amount * 100),
                "kind": request.form["kind"],
                "category": request.form["category"],
                "day": request.form["day"],
            }
            item_id = request.form.get("id")
            result = (
                requests.put(
                    f"{API}/transactions/{int(item_id)}", json=payload, timeout=5
                )
                if item_id
                else requests.post(f"{API}/transactions", json=payload, timeout=5)
            )
            result.raise_for_status()
            return redirect(url_for("dashboard", goal=str(goal)))
        result = requests.get(
            f"{API}/summary", params={"goal_agorot": int(goal * 100)}, timeout=5
        )
        result.raise_for_status()
        rows = requests.get(f"{API}/transactions", timeout=5)
        rows.raise_for_status()
        return render_template(
            "index.html",
            summary=result.json(),
            rows=rows.json(),
            goal=goal,
            today=date.today().isoformat(),
        )
    except (ValueError, InvalidOperation):
        return (
            "Invalid amount or goal. Use positive amounts with up to two decimal places.",
            400,
        )
    except requests.RequestException:
        return "API request failed. Check the backend and submitted data.", 502


@app.post("/delete/<int:item_id>")
def delete(item_id):
    try:
        requests.delete(f"{API}/transactions/{item_id}", timeout=5).raise_for_status()
        return redirect(url_for("dashboard", goal=request.form.get("goal", "2000")))
    except requests.RequestException:
        return "Delete failed.", 502


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.get("/version")
def version():
    return {"version": VERSION, "pod": POD}
