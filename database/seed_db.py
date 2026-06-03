#!/usr/bin/env python3
"""
Seed script — creates drug_analysis.db and populates all tables.
Run: python seed_db.py
"""
import sqlite3, os, pathlib

DB_PATH = pathlib.Path(__file__).parent / "drug_analysis.db"
SCHEMA  = pathlib.Path(__file__).parent / "schema.sql"
def seed():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    cur  = conn.cursor()

    # Apply schema
    cur.executescript(SCHEMA.read_text())

    # --- Conditions ---
    conditions = [
        ("Diabetes",     "E11", "Endocrine"),
        ("Depression",   "F32", "Mental Health"),
        ("Hypertension", "I10", "Cardiovascular"),
        ("Acne",         "L70", "Dermatology"),
        ("Anxiety",      "F41", "Mental Health"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO conditions(name,icd_code,category) VALUES(?,?,?)",
        conditions
    )

    # --- Manufacturers ---
    manufacturers = [
        ("Sun Pharma",    "India", "Mumbai"),
        ("Cipla",         "India", "Mumbai"),
        ("Dr. Reddy's",   "India", "Hyderabad"),
        ("Lupin",         "India", "Mumbai"),
        ("Aurobindo",     "India", "Hyderabad"),
        ("Zydus Cadila",  "India", "Ahmedabad"),
        ("Torrent Pharma","India", "Ahmedabad"),
        ("Alkem Labs",    "India", "Mumbai"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO manufacturers(name,country,city) VALUES(?,?,?)",
        manufacturers
    )
    conn.commit()

    # Fetch IDs
    cond_ids = {r[1]:r[0] for r in cur.execute("SELECT id,name FROM conditions")}
    mfr_ids  = {r[1]:r[0] for r in cur.execute("SELECT id,name FROM manufacturers")}

    # --- Side effects master list ---
    side_effects_master = [
        ("Nausea","mild"), ("Diarrhea","mild"), ("Stomach upset","mild"),
        ("Weight loss","mild"), ("Hypoglycemia","moderate"), ("Weight gain","mild"),
        ("Injection site pain","mild"), ("Nasopharyngitis","mild"), ("Headache","mild"),
        ("Dizziness","mild"), ("Insomnia","moderate"), ("Anxiety","moderate"),
        ("Dry mouth","mild"), ("Fatigue","mild"), ("Edema","moderate"),
        ("Flushing","mild"), ("Cold extremities","mild"), ("Bradycardia","moderate"),
        ("Hyperkalemia","moderate"), ("Cough","mild"), ("Upper respiratory infection","mild"),
        ("Skin dryness","mild"), ("Peeling","mild"), ("Redness","mild"),
        ("Photosensitivity","moderate"), ("Itching","mild"), ("Burning sensation","mild"),
        ("Dry lips","mild"), ("Joint pain","moderate"), ("Mood changes","moderate"),
        ("Esophagal irritation","moderate"), ("Drowsiness","mild"), ("Ataxia","moderate"),
        ("Memory impairment","moderate"), ("Dependence","severe"), ("Constipation","mild"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO side_effects(name,severity) VALUES(?,?)",
        side_effects_master
    )
    conn.commit()
    se_ids = {r[1]:r[0] for r in cur.execute("SELECT id,name FROM side_effects")}

    # --- Drugs + their side effects ---
    drug_data = [
        # (name, generic, condition, manufacturer, class, form, dosage,
        #  rating, effectiveness, satisfaction, success_rate, prescriptions_m, year,
        #  [side_effects_common], [side_effects_uncommon])
        ("Metformin","Metformin HCl","Diabetes","Sun Pharma",
         "Biguanide","Tablet","500mg–2000mg/day",
         8.2,87,83,85,42.0,1995,
         ["Nausea","Diarrhea","Stomach upset"],["Weight loss"]),

        ("Glipizide","Glipizide","Diabetes","Cipla",
         "Sulfonylurea","Tablet","5mg–20mg/day",
         7.4,79,75,78,28.0,1984,
         ["Hypoglycemia","Nausea"],["Weight gain"]),

        ("Insulin Glargine","Insulin Glargine","Diabetes","Dr. Reddy's",
         "Insulin","Injection","Once daily SC",
         8.6,92,86,90,35.0,2000,
         ["Injection site pain","Hypoglycemia"],["Weight gain"]),

        ("Vildagliptin","Vildagliptin","Diabetes","Novartis India",
         "DPP-4 Inhibitor","Tablet","50mg twice daily",
         7.9,82,78,80,18.0,2007,
         ["Nasopharyngitis","Headache"],["Dizziness"]),

        ("Fluoxetine","Fluoxetine HCl","Depression","Lupin",
         "SSRI","Capsule","20mg–60mg/day",
         7.1,74,70,72,22.0,1987,
         ["Insomnia","Nausea","Headache"],["Anxiety"]),

        ("Sertraline","Sertraline HCl","Depression","Sun Pharma",
         "SSRI","Tablet","50mg–200mg/day",
         7.8,80,77,79,31.0,1991,
         ["Nausea","Diarrhea","Insomnia"],["Dry mouth"]),

        ("Escitalopram","Escitalopram","Depression","Cipla",
         "SSRI","Tablet","10mg–20mg/day",
         8.1,84,82,83,26.0,2002,
         ["Nausea","Fatigue","Insomnia"],["Dry mouth"]),

        ("Amitriptyline","Amitriptyline HCl","Depression","Aurobindo",
         "TCA","Tablet","25mg–150mg/day",
         6.8,71,66,70,15.0,1961,
         ["Dry mouth","Constipation","Drowsiness"],["Weight gain"]),

        ("Amlodipine","Amlodipine Besylate","Hypertension","Zydus Cadila",
         "CCB","Tablet","5mg–10mg/day",
         8.4,89,85,87,48.0,1990,
         ["Edema","Headache","Flushing"],["Fatigue"]),

        ("Atenolol","Atenolol","Hypertension","Cipla",
         "Beta Blocker","Tablet","25mg–100mg/day",
         7.6,81,76,80,38.0,1976,
         ["Fatigue","Cold extremities"],["Bradycardia","Dizziness"]),

        ("Losartan","Losartan Potassium","Hypertension","Dr. Reddy's",
         "ARB","Tablet","25mg–100mg/day",
         8.0,85,81,84,33.0,1995,
         ["Dizziness","Hyperkalemia","Cough"],["Fatigue"]),

        ("Telmisartan","Telmisartan","Hypertension","Torrent Pharma",
         "ARB","Tablet","40mg–80mg/day",
         8.3,87,84,86,29.0,1999,
         ["Dizziness","Diarrhea"],["Upper respiratory infection"]),

        ("Tretinoin","Tretinoin","Acne","Alkem Labs",
         "Retinoid","Cream","0.025%–0.1% topical",
         7.5,83,74,80,20.0,1971,
         ["Skin dryness","Peeling","Redness"],["Photosensitivity"]),

        ("Clindamycin","Clindamycin Phosphate","Acne","Lupin",
         "Antibiotic","Gel","1% topical",
         7.2,76,71,75,17.0,1970,
         ["Skin dryness","Itching"],["Burning sensation"]),

        ("Isotretinoin","Isotretinoin","Acne","Sun Pharma",
         "Retinoid","Capsule","0.5–1 mg/kg/day",
         8.9,95,88,93,12.0,1982,
         ["Dry lips","Photosensitivity"],["Joint pain","Mood changes"]),

        ("Doxycycline","Doxycycline Hyclate","Acne","Aurobindo",
         "Antibiotic","Capsule","50mg–100mg/day",
         7.0,73,68,72,14.0,1967,
         ["Nausea","Photosensitivity"],["Esophagal irritation"]),

        ("Alprazolam","Alprazolam","Anxiety","Sun Pharma",
         "Benzodiazepine","Tablet","0.25mg–0.5mg TID",
         7.3,78,74,76,25.0,1981,
         ["Drowsiness","Dizziness"],["Memory impairment","Dependence"]),

        ("Clonazepam","Clonazepam","Anxiety","Cipla",
         "Benzodiazepine","Tablet","0.25mg–2mg/day",
         7.6,81,77,79,19.0,1975,
         ["Drowsiness","Ataxia"],["Memory impairment","Dependence"]),

        ("Escitalopram-Anxiety","Escitalopram","Anxiety","Dr. Reddy's",
         "SSRI","Tablet","10mg–20mg/day",
         8.0,83,80,82,23.0,2002,
         ["Nausea","Insomnia"],["Dry mouth","Fatigue"]),

        ("Buspirone","Buspirone HCl","Anxiety","Zydus Cadila",
         "Azapirone","Tablet","15mg–60mg/day",
         6.9,72,67,70,11.0,1986,
         ["Dizziness","Nausea"],["Headache"]),
    ]

    for row in drug_data:
        (name,generic,cond,mfr,cls,form,dose,
         rating,eff,sat,succ,presc,year,
         common_se,uncommon_se) = row

        # Some manufacturers might not be in our list; handle gracefully
        mfr_id = mfr_ids.get(mfr)
        if mfr_id is None:
            cur.execute("INSERT OR IGNORE INTO manufacturers(name) VALUES(?)",(mfr,))
            conn.commit()
            mfr_id = cur.lastrowid or cur.execute(
                "SELECT id FROM manufacturers WHERE name=?",(mfr,)).fetchone()[0]

        cur.execute("""
            INSERT OR IGNORE INTO drugs
            (name,generic_name,condition_id,manufacturer_id,drug_class,form,
             dosage,rating,effectiveness,satisfaction,success_rate,
             prescriptions_m,approved_year)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,(name,generic,cond_ids[cond],mfr_id,cls,form,dose,
             rating,eff,sat,succ,presc,year))
        drug_id = cur.lastrowid

        for se_name in common_se:
            se_id = se_ids.get(se_name)
            if se_id:
                cur.execute(
                    "INSERT OR IGNORE INTO drug_side_effects VALUES(?,?,?)",
                    (drug_id, se_id, "common"))
        for se_name in uncommon_se:
            se_id = se_ids.get(se_name)
            if se_id:
                cur.execute(
                    "INSERT OR IGNORE INTO drug_side_effects VALUES(?,?,?)",
                    (drug_id, se_id, "uncommon"))

    # --- State pharma data ---
    states = [
        ("Maharashtra",   8.2,6.4,1240, 19.7, 75.7),
        ("Uttar Pradesh", 9.1,7.8,1560, 26.8, 80.9),
        ("Tamil Nadu",    6.4,5.1, 980, 11.1, 78.6),
        ("Karnataka",     5.8,4.6, 870, 15.3, 75.7),
        ("Gujarat",       5.2,4.1, 760, 22.3, 72.6),
        ("Rajasthan",     5.9,4.8, 820, 27.0, 74.2),
        ("West Bengal",   6.8,5.5,1050, 22.9, 87.8),
        ("Andhra Pradesh",5.1,4.0, 740, 15.9, 79.7),
        ("Madhya Pradesh",5.5,4.4, 790, 22.9, 78.6),
        ("Bihar",         6.2,5.2, 890, 25.0, 85.3),
        ("Telangana",     4.8,3.7, 680, 17.4, 78.5),
        ("Kerala",        3.9,3.2, 620, 10.8, 76.3),
        ("Punjab",        3.4,2.6, 520, 31.1, 75.3),
        ("Haryana",       3.1,2.4, 480, 29.1, 76.1),
        ("Delhi",         4.2,3.4, 650, 28.6, 77.2),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO state_pharma"
        "(state_name,prescriptions,patients_m,hospitals,latitude,longitude)"
        " VALUES(?,?,?,?,?,?)",
        states
    )
    conn.commit()
    conn.close()
    print(f"✅  Database seeded → {DB_PATH}")

if __name__ == "__main__":
    seed()