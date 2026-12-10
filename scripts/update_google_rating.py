#!/usr/bin/env python3
"""Met à jour la note Google (note + nombre d'avis) sur les pages FR, EN et IT.

Utilise l'API Google Places (New). La clé est lue dans la variable
d'environnement GOOGLE_PLACES_API_KEY (secret GitHub du même nom).
Aucun avis n'est copié : seuls la note globale, les étoiles, le nombre
d'avis et le lien « Laisser un avis » sont mis à jour.
"""
import json
import os
import re
import sys
import urllib.request

QUERY = "Arbre Sacré de Mahatsinjo, Hell-Ville, Nosy Be, Madagascar"
PAGES = {
    "index.html": {"dec": ",", "word": "avis"},
    "en/index.html": {"dec": ".", "word": "reviews"},
    "it/index.html": {"dec": ",", "word": "recensioni"},
}


def fetch_place(api_key):
    req = urllib.request.Request(
        "https://places.googleapis.com/v1/places:searchText",
        data=json.dumps({"textQuery": QUERY, "languageCode": "fr"}).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": "places.id,places.displayName,places.rating,places.userRatingCount",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    places = data.get("places") or []
    for p in places:
        name = (p.get("displayName") or {}).get("text", "").lower()
        if "mahatsinjo" in name or "arbre sacr" in name:
            return p
    sys.exit(f"Lieu introuvable dans la réponse Google : {[p.get('displayName') for p in places]}")


def stars(rating):
    full = int(rating + 0.5)
    return "&#9733;" * full + "&#9734;" * (5 - full)


def main():
    api_key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if not api_key:
        print("GOOGLE_PLACES_API_KEY absent : mise à jour automatique désactivée, rien à faire.")
        return
    place = fetch_place(api_key)
    rating = place.get("rating")
    count = place.get("userRatingCount")
    place_id = place.get("id")
    if rating is None or count is None:
        sys.exit(f"Réponse incomplète : {place}")
    print(f"Google : {rating} / 5, {count} avis, place id {place_id}")

    for path, loc in PAGES.items():
        with open(path, encoding="utf-8") as f:
            html = f.read()
        new = html
        note = f"{rating:.1f}".replace(".", loc["dec"])
        new = re.sub(r'(<span class="snum">)[^<]*(</span>)', rf"\g<1>{note}\g<2>", new, count=1)
        new = re.sub(r'(<div class="sstars">)[^<]*(</div>)', rf"\g<1>{stars(rating)}\g<2>", new, count=1)
        new = re.sub(rf"(Google &middot; )\d+( {loc['word']})", rf"\g<1>{count}\g<2>", new, count=1)
        if place_id:
            new = re.sub(
                r'href="(?:https://search\.google\.com/local/writereview\?placeid=[^"]*'
                r'|https://www\.google\.com/maps/search/\?api=1[^"]*)"',
                f'href="https://search.google.com/local/writereview?placeid={place_id}"',
                new,
            )
        if new != html:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new)
            print(f"{path} : mis à jour")
        else:
            print(f"{path} : inchangé")


if __name__ == "__main__":
    main()
