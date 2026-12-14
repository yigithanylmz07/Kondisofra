from copy import deepcopy
from uuid import uuid4

import requests
import streamlit as st

s = st.session_state


class Problem(Exception):
    pass


def request(table, method="GET", body=None, **filters):
    if s.get("demo"):
        return local(table, method, body, filters)
    if not s.get("token"):
        st.stop()
    params = {k: f"eq.{v}" for k, v in filters.items()}
    if table == "shares" and method == "GET":
        params["select"] = "id,nickname,days"
    headers = {"Authorization": "Bearer " + s.token}
    if method == "POST" and not table.startswith("rpc/") and table not in ("reports","programs"):
        headers["Prefer"] = "resolution=merge-duplicates,return=minimal"
    try:
        r = s.db.http.request(method, s.db.url + "/rest/v1/" + table,
                              params=params, json=body, headers=headers,
                              timeout=12, allow_redirects=False)
        if r.status_code == 401:
            raise Problem("Oturum geçersiz. Çıkış yapıp tekrar gir.")
        if r.status_code == 409:
            raise Problem("Bu kayıt zaten var.")
        if not 200 <= r.status_code < 300:
            raise Problem(f"Veritabanı işlemi tamamlanamadı ({r.status_code}). Bilgileri kontrol et.")
        return r.json() if r.content else []
    except (requests.RequestException, ValueError):
        raise Problem("Veritabanına ulaşılamadı. Tekrar dene.") from None


def save(table, **row):
    request(table, "POST", {"user_id": s.user_id, **row})


def remove(table, **filters):
    if not filters:
        raise Problem("Silinecek kayıt seçilmedi.")
    request(table, "DELETE", **filters)


def profile():
    rows = request("profiles")
    return rows[0] if rows else {}


def preferences():
    prefs = {"like": [], "dislike": [], "allergy": []}
    for item in request("preferences"):
        prefs[item["kind"]].append(item["name"])
    return prefs


def start_demo():
    s.demo = True
    s.user_id = "demo"
    s.memory = {}
    example_data()


def example_data():
    save("profiles", nickname="Deniz", age=24, gender="Erkek", height_cm=178,
         weight_kg=75, target_kg=75, goal="maintain")
    save("recipes", name="Muzlu yulaf", minutes=5, kcal=385, protein_g=14,
         ingredients=[{"name":"Yulaf","grams":50},{"name":"Muz","grams":100},
                      {"name":"Yoğurt","grams":175}],
         instructions="1. Muzu dilimle. 2. Yulaf ve yoğurtla karıştır.")
    for name in ["Yulaf","Muz","Yoğurt","Bulgur","Tavuk","Pirinç","Domates"]:
        save("pantry", name=name, grams=None)
    save("preferences", kind="like", name="Muz")
    save("workouts", day_no=1, activity="Koşu", duration="30 dk", intensity="Orta")


def local(table, method, body, filters):
    rows = s.memory.setdefault(table, [])
    if method == "GET":
        return deepcopy(rows)
    if method == "DELETE":
        s.memory[table] = [r for r in rows if not all(r[k] == v for k, v in filters.items())]
        return
    keys = {"profiles": ["user_id"], "preferences": ["kind", "name"],
            "pantry": ["name"], "workouts": ["day_no"]}.get(table, ["id"])
    if keys == ["id"]:
        body.setdefault("id", str(uuid4()))
    for r in rows:
        if all(r[k] == body[k] for k in keys):
            r.update(body)
            return
    rows.append(deepcopy(body))


