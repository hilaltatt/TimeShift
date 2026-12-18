"""Gemini API erişim kontrolü (ücretsiz katman).

    python scripts/test_api.py           # anahtar var mı + erişilebilir Flash/Flash-Lite modellerini listeler (1 liste isteği)
    python scripts/test_api.py --call    # .env'deki GEMINI_MODEL ile TEK küçük üretim isteği

API anahtarı hiçbir zaman ekrana yazdırılmaz. Ücretli modele geçiş yapılmaz.
Not: Model listesinde görünmek, modelin ücretsiz katmanda kullanılabildiğini garanti etmez;
güncel ücretsiz katman limitlerini https://ai.google.dev/gemini-api/docs/rate-limits ve AI Studio'daki
hesap kotası sayfasından doğrulayın.
"""
from __future__ import annotations

import argparse
import sys

import _bootstrap  # noqa: F401
from config import Settings, get_api_key, mask_secret


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--call", action="store_true")
    ap.add_argument("--probe", action="store_true",
                    help="metin üreten her Flash/Flash-Lite modelini 1 küçük istekle dener (model başına 1 istek)")
    args = ap.parse_args()
    key = get_api_key()
    s = Settings()
    print(f"GEMINI_API_KEY: {'bulundu ' + mask_secret(key) if key else 'YOK'}")
    print(f"GEMINI_MODEL : {s.gemini_model or '(tanımlı değil)'}")
    if not key:
        print("→ .env dosyasına Google AI Studio'dan aldığınız ücretsiz anahtarı ekleyin. Diğer modlar (demo/test) anahtarsız çalışır.")
        return 1
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=30_000))
    try:
        models = list(client.models.list())
    except Exception as exc:
        print(f"Model listesi alınamadı: {type(exc).__name__}: {str(exc)[:200]}")
        return 2
    gen = [m for m in models if "generateContent" in (getattr(m, "supported_actions", None) or [])]
    flash = [m for m in gen if "flash" in m.name.lower()]
    print(f"\ngenerateContent destekleyen {len(gen)} model; Flash/Flash-Lite sınıfı:")
    for m in flash:
        print(f"  {m.name.replace('models/', ''):40s} {getattr(m, 'display_name', '')}")
    if not flash:
        print("  (bulunamadı) – AI Studio'daki model listesini kontrol edin.")
    print("\nSeçtiğiniz modeli .env içinde GEMINI_MODEL=... olarak yazın (ör. listeden bir flash-lite modeli).")
    if args.probe:
        skip = ("image", "omni", "tts", "audio", "live")
        cands = [m.name.replace("models/", "") for m in flash if not any(k in m.name.lower() for k in skip)]
        print(f"\n{len(cands)} metin modeli deneniyor (her biri kendi kotasından 1 istek harcar):")
        working = []
        for name in cands:
            try:
                r = client.models.generate_content(model=name, contents="Sadece 'tamam' yaz.")
                print(f"  ÇALIŞIYOR   {name}")
                working.append(name)
            except Exception as exc:
                code = getattr(exc, "code", "?")
                why = {404: "hesapta kullanılamıyor", 429: "kota dolu", 503: "şu an aşırı yoğun",
                       403: "yetki yok", 400: "geçersiz istek"}.get(code, type(exc).__name__)
                print(f"  HATA {code}    {name}  ({why})")
        if working:
            lite = [w for w in working if "lite" in w]
            best = (lite or working)[0]
            print(f"\nÖneri: .env içinde GEMINI_MODEL={best}")
        else:
            print("\nHiçbir model şu an yanıt vermedi; birkaç dakika sonra tekrar deneyin.")
        return 0
    if args.call:
        if not s.gemini_model:
            print("GEMINI_MODEL tanımlı değil.")
            return 1
        try:
            r = client.models.generate_content(model=s.gemini_model, contents="Sadece 'tamam' yaz.")
            u = r.usage_metadata
            print(f"\nCanlı test başarılı: {r.text.strip()[:40]!r} · tokens in={u.prompt_token_count} out={u.candidates_token_count}")
        except Exception as exc:
            print(f"\nCanlı test başarısız: {type(exc).__name__}: {str(exc)[:300]}")
            return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
