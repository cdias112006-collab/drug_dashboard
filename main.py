from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
import os
from typing import Optional

app = FastAPI(title="Drug Analysis India")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "database", "drug_analysis.db")
FRONTEND = os.path.join(BASE_DIR, "frontend")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def rows(conn, sql, params=()):
    return [dict(r) for r in conn.execute(sql, params).fetchall()]

def one(conn, sql, params=()):
    r = conn.execute(sql, params).fetchone()
    return dict(r) if r else None

# ─── Frontend ──────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return FileResponse(os.path.join(FRONTEND, "index.html"))

# ─── /api/overview ────────────────────────────────────────────────────────
@app.get("/api/overview")
def overview():
    conn = db()
    kpis = one(conn, """
        SELECT
          COUNT(*) as total_drugs,
          ROUND(AVG(rating),1) as avg_rating,
          ROUND(AVG(effectiveness),1) as avg_effectiveness,
          ROUND(AVG(success_rate),1) as avg_success_rate,
          ROUND(SUM(prescriptions_m),1) as total_prescriptions_m
        FROM drugs
    """)
    kpis["total_conditions"] = one(conn, "SELECT COUNT(*) c FROM conditions")["c"]
    kpis["total_side_effects"] = one(conn, "SELECT COUNT(DISTINCT side_effect_id) c FROM drug_side_effects")["c"]

    top_prescribed = rows(conn, """
        SELECT d.name, d.prescriptions_m, d.rating, c.name condition
        FROM drugs d JOIN conditions c ON d.condition_id=c.id
        ORDER BY d.prescriptions_m DESC LIMIT 10
    """)
    top_rated = rows(conn, """
        SELECT d.name, d.rating, d.effectiveness, c.name condition
        FROM drugs d JOIN conditions c ON d.condition_id=c.id
        ORDER BY d.rating DESC LIMIT 10
    """)
    by_condition = rows(conn, """
        SELECT c.name condition, COUNT(*) drug_count,
               ROUND(AVG(d.rating),2) avg_rating,
               ROUND(AVG(d.effectiveness),1) avg_effectiveness,
               ROUND(SUM(d.prescriptions_m),1) total_prescriptions
        FROM drugs d JOIN conditions c ON d.condition_id=c.id
        GROUP BY c.name
    """)
    conn.close()
    return {"kpis": kpis, "top_prescribed": top_prescribed, "top_rated": top_rated, "by_condition": by_condition}

# ─── /api/drugs ────────────────────────────────────────────────────────────
SAFE_SORT = {"rating","effectiveness","success_rate","prescriptions_m","name","satisfaction","approved_year"}

@app.get("/api/drugs")
def get_drugs(
    condition: Optional[str] = None,
    drug_class: Optional[str] = None,
    severity: Optional[str] = None,          # filter by max side-effect severity
    sort_by: str = "rating",
    order: str = "desc",
    search: Optional[str] = None,
    limit: int = 50
):
    if sort_by not in SAFE_SORT: sort_by = "rating"
    if order not in ("asc","desc"): order = "desc"

    conn = db()
    where, params = [], []

    if condition:
        where.append("c.name = ?"); params.append(condition)
    if drug_class:
        where.append("d.drug_class = ?"); params.append(drug_class)
    if search:
        where.append("(d.name LIKE ? OR d.generic_name LIKE ? OR d.drug_class LIKE ?)")
        params += [f"%{search}%", f"%{search}%", f"%{search}%"]

    w = "WHERE " + " AND ".join(where) if where else ""
    sql = f"""
        SELECT d.id, d.name, d.generic_name, d.drug_class, d.form, d.dosage,
               d.rating, d.effectiveness, d.satisfaction, d.success_rate,
               d.prescriptions_m, d.approved_year,
               c.name condition, m.name manufacturer
        FROM drugs d
        JOIN conditions c ON d.condition_id=c.id
        JOIN manufacturers m ON d.manufacturer_id=m.id
        {w}
        ORDER BY d.{sort_by} {order}
        LIMIT ?
    """
    params.append(limit)
    drug_list = rows(conn, sql, params)

    # Attach side effects
    for drug in drug_list:
        drug["side_effects"] = rows(conn, """
            SELECT se.name, se.severity, dse.frequency
            FROM drug_side_effects dse
            JOIN side_effects se ON se.id=dse.side_effect_id
            WHERE dse.drug_id=?
            ORDER BY CASE se.severity WHEN 'severe' THEN 1 WHEN 'moderate' THEN 2 ELSE 3 END,
                     CASE dse.frequency WHEN 'common' THEN 1 WHEN 'uncommon' THEN 2 ELSE 3 END
        """, (drug["id"],))

    # Filter by max severity if requested
    if severity:
        SEV_RANK = {"mild": 1, "moderate": 2, "severe": 3}
        allowed = SEV_RANK.get(severity, 3)
        drug_list = [d for d in drug_list if all(SEV_RANK.get(se["severity"],1) <= allowed for se in d["side_effects"])]

    classes = rows(conn, "SELECT DISTINCT drug_class FROM drugs WHERE drug_class IS NOT NULL ORDER BY drug_class")
    conn.close()
    return {"drugs": drug_list, "drug_classes": [r["drug_class"] for r in classes]}

# ─── /api/drugs/{id} — DETAIL PANEL ───────────────────────────────────────
@app.get("/api/drugs/{drug_id}")
def get_drug_detail(drug_id: int):
    conn = db()
    drug = one(conn, """
        SELECT d.*, c.name condition, c.icd_code, c.category condition_category,
               m.name manufacturer, m.city mfr_city
        FROM drugs d
        JOIN conditions c ON d.condition_id=c.id
        JOIN manufacturers m ON d.manufacturer_id=m.id
        WHERE d.id=?
    """, (drug_id,))
    if not drug:
        conn.close()
        return JSONResponse({"error": "Not found"}, 404)

    drug["side_effects"] = rows(conn, """
        SELECT se.name, se.severity, dse.frequency
        FROM drug_side_effects dse
        JOIN side_effects se ON se.id=dse.side_effect_id
        WHERE dse.drug_id=?
        ORDER BY CASE se.severity WHEN 'severe' THEN 1 WHEN 'moderate' THEN 2 ELSE 3 END,
                 CASE dse.frequency WHEN 'common' THEN 1 WHEN 'uncommon' THEN 2 ELSE 3 END
    """, (drug_id,))

    # Peer drugs (same condition, excluding self)
    drug["peers"] = rows(conn, """
        SELECT d.id, d.name, d.rating, d.effectiveness, d.success_rate
        FROM drugs d WHERE d.condition_id=(SELECT condition_id FROM drugs WHERE id=?)
        AND d.id != ? ORDER BY d.rating DESC
    """, (drug_id, drug_id))

    # Handling advice by severity
    drug["handling"] = _handling_advice(drug["side_effects"])
    conn.close()
    return drug

def _handling_advice(side_effects):
    advice = []
    for se in side_effects:
        name = se["name"].lower()
        sev  = se["severity"]
        freq = se["frequency"]
        tip  = None
        if "nausea" in name or "vomiting" in name or "stomach" in name:
            tip = "Take with food or milk to reduce GI discomfort."
        elif "dizziness" in name or "drowsiness" in name or "ataxia" in name:
            tip = "Avoid driving or operating machinery. Rise slowly from seated position."
        elif "insomnia" in name:
            tip = "Take dose in the morning. Maintain consistent sleep schedule."
        elif "hypoglycemia" in name:
            tip = "Monitor blood sugar regularly. Keep glucose tablets handy."
        elif "injection site" in name:
            tip = "Rotate injection sites. Apply gentle pressure post-injection."
        elif "photosensitivity" in name:
            tip = "Use broad-spectrum SPF 30+ sunscreen. Avoid prolonged sun exposure."
        elif "dry" in name:
            tip = "Stay well-hydrated. Use moisturiser or lip balm as needed."
        elif "edema" in name or "swelling" in name:
            tip = "Elevate legs when resting. Reduce sodium intake."
        elif "hyperkalemia" in name:
            tip = "Limit high-potassium foods (bananas, oranges). Monitor K+ levels."
        elif "bradycardia" in name:
            tip = "Monitor pulse regularly. Report readings below 50 bpm to doctor."
        elif "dependence" in name:
            tip = "⚠ Do not discontinue abruptly. Taper under medical supervision."
        elif "memory" in name or "confusion" in name:
            tip = "Use pill reminders. Avoid alcohol. Discuss cognitive side-effects with doctor."
        elif "weight gain" in name or "weight loss" in name:
            tip = "Track weight weekly. Maintain balanced diet and regular activity."
        elif "cough" in name:
            tip = "Persistent cough: discuss switching to ARB alternative with doctor."
        elif "peeling" in name or "redness" in name or "dryness" in name or "burning" in name:
            tip = "Apply a fragrance-free moisturiser. Reduce frequency if irritation is severe."
        elif "mood" in name or "anxiety" in name or "depression" in name:
            tip = "Track mood changes in a journal. Contact doctor if symptoms worsen."

        if tip:
            advice.append({
                "effect": se["name"],
                "severity": sev,
                "frequency": freq,
                "tip": tip
            })
    return advice

# ─── /api/ratings ─────────────────────────────────────────────────────────
@app.get("/api/ratings")
def get_ratings(sort_by: str = "rating", order: str = "desc"):
    if sort_by not in SAFE_SORT: sort_by = "rating"
    if order not in ("asc","desc"): order = "desc"
    conn = db()
    drug_list = rows(conn, f"""
        SELECT d.name, d.rating, d.effectiveness, d.satisfaction, d.success_rate,
               c.name condition
        FROM drugs d JOIN conditions c ON d.condition_id=c.id
        ORDER BY d.{sort_by} {order}
    """)
    by_condition = rows(conn, """
        SELECT c.name condition, ROUND(AVG(d.rating),2) avg_rating
        FROM drugs d JOIN conditions c ON d.condition_id=c.id
        GROUP BY c.name ORDER BY avg_rating DESC
    """)
    conn.close()
    return {"drugs": drug_list, "by_condition": by_condition}

# ─── /api/side-effects ────────────────────────────────────────────────────
@app.get("/api/side-effects")
def get_side_effects(condition: Optional[str] = None, sort_by: str = "freq", severity: Optional[str] = None):
    conn = db()
    w = "WHERE c.name=?" if condition else ""
    params = (condition,) if condition else ()
    se_list = rows(conn, f"""
        SELECT se.name, se.severity, dse.frequency, COUNT(*) drug_count
        FROM drug_side_effects dse
        JOIN side_effects se ON se.id=dse.side_effect_id
        JOIN drugs d ON d.id=dse.drug_id
        JOIN conditions c ON c.id=d.condition_id
        {w}
        GROUP BY se.name, se.severity, dse.frequency
        ORDER BY drug_count DESC
    """, params)

    if severity:
        se_list = [s for s in se_list if s["severity"] == severity]

    by_condition = rows(conn, """
        SELECT c.name condition, COUNT(DISTINCT dse.side_effect_id) unique_se
        FROM drug_side_effects dse
        JOIN drugs d ON d.id=dse.drug_id
        JOIN conditions c ON c.id=d.condition_id
        GROUP BY c.name
    """)
    # Severity breakdown
    sev_breakdown = rows(conn, """
        SELECT se.severity, COUNT(*) count
        FROM drug_side_effects dse JOIN side_effects se ON se.id=dse.side_effect_id
        GROUP BY se.severity
    """)
    conn.close()
    return {"side_effects": se_list, "by_condition": by_condition, "severity_breakdown": sev_breakdown}

# ─── /api/conditions ──────────────────────────────────────────────────────
@app.get("/api/conditions")
def get_conditions(conditions: Optional[str] = None, sort_by: str = "rating", order: str = "desc"):
    if sort_by not in SAFE_SORT: sort_by = "rating"
    if order not in ("asc","desc"): order = "desc"
    conn = db()
    cond_list = conditions.split(",") if conditions else []
    if cond_list:
        placeholders = ",".join("?" * len(cond_list))
        drug_list = rows(conn, f"""
            SELECT d.name, d.rating, d.effectiveness, d.satisfaction,
                   d.success_rate, d.prescriptions_m, c.name condition
            FROM drugs d JOIN conditions c ON d.condition_id=c.id
            WHERE c.name IN ({placeholders})
            ORDER BY d.{sort_by} {order}
        """, cond_list)
    else:
        drug_list = rows(conn, f"""
            SELECT d.name, d.rating, d.effectiveness, d.satisfaction,
                   d.success_rate, d.prescriptions_m, c.name condition
            FROM drugs d JOIN conditions c ON d.condition_id=c.id
            ORDER BY d.{sort_by} {order}
        """)
    heatmap = rows(conn, f"""
        SELECT d.name, d.rating, d.effectiveness, d.satisfaction,
               d.success_rate, c.name condition
        FROM drugs d JOIN conditions c ON d.condition_id=c.id
        {"WHERE c.name IN ("+",".join("?"*len(cond_list))+")" if cond_list else ""}
        ORDER BY d.rating DESC
    """, cond_list if cond_list else [])
    conn.close()
    return {"drugs": drug_list, "heatmap": heatmap}

# ─── /api/effectiveness ───────────────────────────────────────────────────
@app.get("/api/effectiveness")
def get_effectiveness(condition: Optional[str] = None, sort_by: str = "effectiveness"):
    if sort_by not in SAFE_SORT: sort_by = "effectiveness"
    conn = db()
    w = "WHERE c.name=?" if condition else ""
    params = (condition,) if condition else ()
    drug_list = rows(conn, f"""
        SELECT d.name, d.rating, d.effectiveness, d.satisfaction,
               d.success_rate, d.prescriptions_m, c.name condition
        FROM drugs d JOIN conditions c ON d.condition_id=c.id
        {w} ORDER BY d.{sort_by} DESC
    """, params)
    radar = rows(conn, f"""
        SELECT d.name, d.rating, d.effectiveness, d.satisfaction,
               d.success_rate, d.prescriptions_m
        FROM drugs d JOIN conditions c ON d.condition_id=c.id
        {w} ORDER BY d.rating DESC LIMIT 5
    """, params)
    conn.close()
    return {"drugs": drug_list, "radar": radar}

# ─── /api/geo ─────────────────────────────────────────────────────────────
@app.get("/api/geo")
def get_geo(sort_by: str = "prescriptions"):
    safe = {"prescriptions","patients_m","hospitals"}
    if sort_by not in safe: sort_by = "prescriptions"
    conn = db()
    states = rows(conn, f"""
        SELECT state_name, prescriptions, patients_m, hospitals, latitude, longitude
        FROM state_pharma ORDER BY {sort_by} DESC
    """)
    conn.close()
    return {"states": states}

# ─── /api/compare ─────────────────────────────────────────────────────────
@app.get("/api/compare")
def compare_drugs(ids: str = Query(..., description="Comma-separated drug IDs")):
    id_list = [int(x) for x in ids.split(",") if x.strip().isdigit()]
    if not id_list:
        return {"error": "No valid IDs"}
    conn = db()
    placeholders = ",".join("?" * len(id_list))
    drug_list = rows(conn, f"""
        SELECT d.id, d.name, d.generic_name, d.drug_class, d.form, d.dosage,
               d.rating, d.effectiveness, d.satisfaction, d.success_rate,
               d.prescriptions_m, d.approved_year,
               c.name condition, m.name manufacturer
        FROM drugs d
        JOIN conditions c ON d.condition_id=c.id
        JOIN manufacturers m ON d.manufacturer_id=m.id
        WHERE d.id IN ({placeholders})
    """, id_list)
    for drug in drug_list:
        drug["side_effects"] = rows(conn, """
            SELECT se.name, se.severity, dse.frequency
            FROM drug_side_effects dse
            JOIN side_effects se ON se.id=dse.side_effect_id
            WHERE dse.drug_id=?
        """, (drug["id"],))
    conn.close()
    return {"drugs": drug_list}