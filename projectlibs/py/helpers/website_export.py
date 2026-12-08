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


JSON_FG_CONFORMS_TO = "http://www.opengis.net/spec/json-fg-1/0.2/conf/core"


def _build_time(temporal_str: str | None) -> dict | None:
    """Convert an ISO 8601-2 date or period string to a JSON-FG time object.

    "1738~" -> {"date": "1738~"}; "1782/1785" -> {"interval": ["1782", "1785"]};
    "/1800" -> {"interval": ["..", "1800"]}; "1782/" -> {"interval": ["1782", ".."]}.
    """
    if not temporal_str:
        return None
    temporal_str = temporal_str.strip()
    if not temporal_str:
        return None
    if "/" in temporal_str:
        start, end = temporal_str.split("/", 1)
        return {"interval": [start.strip() or "..", end.strip() or ".."]}
    return {"date": temporal_str}


def _build_geometry(location) -> dict | None:
    """GeoJSON Point of a HerrnhutLocation, or None without coordinates."""
    coords = getattr(location, "coordinates", None)
    if not coords:
        return None
    return {"type": "Point", "coordinates": [coords["lon"], coords["lat"]]}


def _location_properties(location) -> dict:
    """Minimal properties dict describing the location."""
    return {
        "location_wikidata": getattr(getattr(location, "wikidata", None), "url", None),
        "place_name": getattr(getattr(location, "name", None), "value", None),
    }


def _trajectory_feature(feature_type: str, time, geometry, properties) -> dict:
    return {
        "type": "Feature",
        "featureType": feature_type,
        "time": time,
        "geometry": geometry,
        "properties": properties,
    }


def create_life_trajectory(person, registry) -> dict:
    """JSON-FG FeatureCollection of a person's birth, death and places of effect.

    Only events whose location has coordinates become features.
    """
    features = []

    for kind in ("birth", "death"):
        state = getattr(person, kind)
        date = getattr(state, "date", None)
        if date is None:
            continue
        loc = registry.location(getattr(state, "location", None))
        geometry = _build_geometry(loc)
        if geometry is not None:
            features.append(
                _trajectory_feature(
                    kind,
                    _build_time(getattr(date, "date", None)),
                    geometry,
                    _location_properties(loc),
                )
            )

    for poe in person.places_of_effect or []:
        loc = registry.location(getattr(poe, "place", None))
        geometry = _build_geometry(loc)
        if geometry is None:
            continue
        temporal_str = getattr(getattr(poe, "temporal", None), "raw", "").strip()
        props = _location_properties(loc)
        props["institution"] = getattr(poe, "institution", "").strip() or None
        props["occupation"] = getattr(poe, "occupation", "").strip() or None
        features.append(
            _trajectory_feature(
                "place_of_effect", _build_time(temporal_str), geometry, props
            )
        )

    return {
        "type": "FeatureCollection",
        "conformsTo": [JSON_FG_CONFORMS_TO],
        "features": features,
    }
