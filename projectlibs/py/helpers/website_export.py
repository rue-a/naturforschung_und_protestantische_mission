"""JSON serialization helpers for field datatypes.

Counterpart to helpers/dikusa_export.py: the datatypes only parse and validate,
the output shapes are defined here. All helpers return None for an absent
value (None) so call sites don't need `if x else None`.
The registry is duck-typed (see projectlibs/py/registry.py).
"""

from __future__ import annotations

from collections import defaultdict

from projectlibs.py.field_datatypes import URL, LiteratureID


def source_dict(x, registry) -> dict | None:
    """Serialize the .source of a datatype to {type, ...} or None."""
    source = getattr(x, "source", None)
    if source is None:
        return None
    doc = getattr(source, "document", None)
    if doc is None:
        return None
    if hasattr(doc, "url"):
        return {"type": "Web", "label": doc.url}
    if isinstance(doc, LiteratureID):
        ref = registry.resolve_literature(doc)
        return {"type": "Druck", **{k: v for k, v in ref.items() if k != "source"}}
    ref = registry.resolve_manuscript(doc)
    return {"type": "Manuskript", **{k: v for k, v in ref.items() if k != "source"}}


def labelled(x, registry) -> dict | None:
    """{label, source} for String and URL."""
    if x is None:
        return None
    label = getattr(x, "url", None) if isinstance(x, URL) else getattr(x, "value", None)
    return {"label": label, "source": source_dict(x, registry)}


def date(x, registry) -> dict | None:
    """{label, source} for ISO8601_2_Date."""
    if x is None:
        return None
    return {"label": x.formatted(), "source": source_dict(x, registry)}


def encoded(x, registry) -> dict | None:
    """{code, label, source} for EncodedString."""
    if x is None:
        return None
    return {
        "code": getattr(x, "encoded_value", None),
        "label": getattr(x, "decoded_value", None),
        "source": source_dict(x, registry),
    }


def _person_ref(person) -> dict:
    wikidata_obj = getattr(getattr(person, "links", None), "wikidata", None)
    wikidata_url = getattr(wikidata_obj, "url", None)
    return {
        "id": getattr(getattr(person, "id", None), "id", None),
        "name": getattr(getattr(person.name, "preferred", None), "value", None),
        "wikidata": wikidata_url,
    }


def _compute_events(persons: dict) -> dict[str, dict]:
    """Return per-location person lists derived from all persons.

    For every HerrnhutPerson, three event types are tracked per location:
      - births:           person was born there  → {id, name, date}
      - deaths:           person died there      → {id, name, date}
      - places_of_effect: person had a POE there → {id, name, temporal, institution, occupation}

    Each person appears at most once per birth/death category. POE entries
    are per role, but exact duplicates (same person + temporal + institution
    + occupation) are suppressed.
    """
    result: dict[str, dict] = defaultdict(
        lambda: {"births": [], "deaths": [], "places_of_effect": []}
    )
    seen_births: dict[str, set] = defaultdict(set)
    seen_deaths: dict[str, set] = defaultdict(set)
    seen_poe: dict[str, set] = defaultdict(set)

    for person in persons.values():
        base = _person_ref(person)
        pid = base["id"]

        birth_id = getattr(
            getattr(getattr(person, "birth", None), "location", None), "id", None
        )
        if birth_id and pid not in seen_births[birth_id]:
            date_obj = getattr(getattr(person, "birth", None), "date", None)
            result[birth_id]["births"].append(
                {
                    **base,
                    "date": date_obj.iso8601_2_string() if date_obj else None,
                    "date_formatted": date_obj.formatted() if date_obj else None,
                }
            )
            seen_births[birth_id].add(pid)

        death_id = getattr(
            getattr(getattr(person, "death", None), "location", None), "id", None
        )
        if death_id and pid not in seen_deaths[death_id]:
            date_obj = getattr(getattr(person, "death", None), "date", None)
            result[death_id]["deaths"].append(
                {
                    **base,
                    "date": date_obj.iso8601_2_string() if date_obj else None,
                    "date_formatted": date_obj.formatted() if date_obj else None,
                }
            )
            seen_deaths[death_id].add(pid)

        for poe in getattr(person, "places_of_effect", []):
            place = getattr(getattr(poe, "place", None), "id", None)
            if not place:
                continue
            temporal = (
                poe.temporal.iso8601_2_string()
                if getattr(poe, "temporal", None)
                else None
            )
            temporal_label = (
                poe.temporal.formatted() if getattr(poe, "temporal", None) else None
            )
            institution = (getattr(poe, "institution", "") or "").strip() or None
            occupation = (getattr(poe, "occupation", "") or "").strip() or None
            key = (pid, temporal, institution, occupation)
            if key not in seen_poe[place]:
                result[place]["places_of_effect"].append(
                    {
                        **base,
                        "temporal": temporal,
                        "temporal_formatted": temporal_label,
                        "institution": institution,
                        "occupation": occupation,
                    }
                )
                seen_poe[place].add(key)

    return dict(result)


def create_feature_collection(locations: dict, registry, persons: dict) -> dict:
    """Serialize all locations as a JSON-FG FeatureCollection with events."""
    events = _compute_events(persons)
    _zero = {"births": [], "deaths": [], "places_of_effect": []}
    features = []
    for loc in locations.values():
        feature = loc.to_dict(registry)
        feature["properties"]["events"] = events.get(feature["id"], _zero)
        features.append(feature)
    return {
        "type": "FeatureCollection",
        "conformsTo": ["http://www.opengis.net/spec/json-fg-1/0.2/conf/core"],
        "features": features,
    }
