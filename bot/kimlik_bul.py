"""Anahtarın çalıştığını doğrular ve bağlı Instagram hesabının kimliğini bulur. Anahtarı ekrana yazmaz."""
import json

import instagram

denemeler = [
    ("me", {"fields": "id,name"}),
    ("me/accounts", {"fields": "name,instagram_business_account{id,username}"}),
    ("me/businesses", {"fields": "id,name"}),
]
sonuc = {}
for yol, p in denemeler:
    try:
        sonuc[yol] = instagram._istek("GET", yol, **p)
    except Exception as e:
        sonuc[yol] = {"hata": str(e)[:300]}

for b in sonuc.get("me/businesses", {}).get("data", []):
    for kenar in ("owned_instagram_accounts", "instagram_accounts", "client_instagram_assets"):
        try:
            sonuc[f"{b['name']}/{kenar}"] = instagram._istek("GET", f"{b['id']}/{kenar}", fields="id,username")
        except Exception as e:
            sonuc[f"{b['name']}/{kenar}"] = {"hata": str(e)[:200]}

print(json.dumps(sonuc, ensure_ascii=False, indent=1))
