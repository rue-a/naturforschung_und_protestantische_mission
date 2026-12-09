"""JSON serialization helpers for field datatypes.

Counterpart to helpers/dikusa_export.py: the datatypes only parse and validate,
the output shapes are defined here. All helpers return None for an absent
value (None) so call sites don't need `if x else None`.
`Registry` (defined below) resolves cross-reference IDs to labels and links.
"""

from __future__ import annotations

from collections import defaultdict

from projectlibs.py.field_datatypes import URL, LiteratureID


class Registry:
    """Holds all top-level object collections and resolves cross-references.

    Each resolve_* method accepts an ID object (with a .id attribute) or a
    plain ID string and returns a dict with "id", "label", and "link" keys,
    or None if the input is absent.
    """

    def __init__(
        self,
        persons=None,
        locations=None,
        archives=None,
        manuscripts=None,
        literature=None,
        collections=None,
    ):
        self._persons = self._index(persons)
        self._locations = self._index(locations)
        self._archives = self._index(archives)
        self._manuscripts = self._index(manuscripts)
        self._literature = self._index(literature)
        self._collections = self._index(collections)

    @staticmethod
    def _index(d: dict | None) -> dict:
        if not d:
            return {}
        result = {}
        for obj in d.values():
            key = getattr(getattr(obj, "id", None), "id", None)
            if key:
                result[key] = obj
        return result

    @staticmethod
    def _id_str(id_obj_or_str) -> str | None:
        if id_obj_or_str is None:
            return None
        if isinstance(id_obj_or_str, str):
            return id_obj_or_str or None
        return getattr(id_obj_or_str, "id", None)

    @staticmethod
    def _ref(raw_id: str, label, link) -> dict:
        return {
            "id": raw_id,
            "label": label if label else f"[fallback value: {raw_id}]",
            "link": link,
        }

    def location(self, id_obj_or_str):
        """Return the HerrnhutLocation for an ID object or string, or None."""
        raw = self._id_str(id_obj_or_str)
        return self._locations.get(raw) if raw else None

    def resolve_person(self, id_obj) -> dict | None:
        raw = self._id_str(id_obj)
        if not raw:
            return None
        obj = self._persons.get(raw)
        label = (
            getattr(
                getattr(getattr(obj, "name", None), "preferred", None), "value", None
            )
            if obj
            else None
        )
        link = (
            getattr(getattr(getattr(obj, "links", None), "wikidata", None), "url", None)
            if obj
            else None
        )
        return self._ref(raw, label, link)

    def resolve_location(self, id_obj_or_str) -> dict | None:
        raw = (
            self._id_str(id_obj_or_str)
            if not isinstance(id_obj_or_str, str)
            else (id_obj_or_str or None)
        )
        if not raw:
            return None
        obj = self._locations.get(raw)
        label = getattr(getattr(obj, "name", None), "value", None) if obj else None
        link = getattr(getattr(obj, "wikidata", None), "url", None) if obj else None
        return self._ref(raw, label, link)

    def resolve_archive(self, id_obj) -> dict | None:
        raw = self._id_str(id_obj)
        if not raw:
            return None
        obj = self._archives.get(raw)
        label = getattr(getattr(obj, "name", None), "value", None) if obj else None
        link = getattr(getattr(obj, "link", None), "url", None) if obj else None
        abbrevs = getattr(obj, "abbreviations", []) if obj else []
        abbrev = getattr(abbrevs[0], "value", None) if abbrevs else None
        result = self._ref(raw, label, link)
        if abbrev:
            result["abbreviation"] = abbrev
        return result

    def resolve_manuscript(self, id_obj) -> dict | None:
        raw = self._id_str(id_obj)
        if not raw:
            return None
        obj = self._manuscripts.get(raw)
        label = getattr(getattr(obj, "title", None), "value", None) if obj else None
        link = getattr(getattr(obj, "permalink", None), "url", None) if obj else None
        signature = (
            getattr(getattr(obj, "signature", None), "value", None) if obj else None
        )
        archive_ref = (
            self.resolve_archive(getattr(obj, "archive", None)) if obj else None
        )
        archive_label = archive_ref.get("label") if archive_ref else None
        archive_abbrev = archive_ref.get("abbreviation") if archive_ref else None
        result = self._ref(raw, label, link)
        if signature:
            result["signature"] = signature
        if archive_label:
            result["archive"] = archive_label
        if archive_abbrev:
            result["archive_abbreviation"] = archive_abbrev
        return result

    def resolve_literature(self, id_obj) -> dict | None:
        raw = self._id_str(id_obj)
        if not raw:
            return None
        obj = self._literature.get(raw)
        label = getattr(getattr(obj, "title", None), "value", None) if obj else None
        link = getattr(getattr(obj, "permalink", None), "url", None) if obj else None
        return self._ref(raw, label, link)

    def resolve_collection(self, id_obj) -> dict | None:
        raw = self._id_str(id_obj)
        if not raw:
            return None
        obj = self._collections.get(raw)
        label = getattr(getattr(obj, "name", None), "value", None) if obj else None
        link = getattr(getattr(obj, "website", None), "url", None) if obj else None
        nybg = (
            getattr(getattr(obj, "nybg_herbarium_code", None), "value", None)
            if obj
            else None
        )
        institutions = (
            [getattr(h, "value", None) for h in obj.holding_institutions]
            if obj and getattr(obj, "holding_institutions", None)
            else []
        )
        return {
            **self._ref(raw, label, link),
            "nybg_herbarium_code": nybg,
            "holding_institutions": institutions,
        }

    def resolve_work(self, work_id_obj) -> dict | None:
        """WorkID wraps a LiteratureID or ManuscriptID in .document."""
        if work_id_obj is None:
            return None
        inner = getattr(work_id_obj, "document", None)
        if inner is None:
            return None
        if isinstance(inner, LiteratureID):
            return self.resolve_literature(inner)
        return self.resolve_manuscript(inner)

    # ------------------------------------------------------------------
    # Attested variants: resolve + attach source from the ID object
    # ------------------------------------------------------------------

    def resolve_person_attested(self, p) -> dict | None:
        ref = self.resolve_person(p)
        return {**ref, "source": source_dict(p, self)} if ref else None

    def resolve_location_attested(self, loc) -> dict | None:
        ref = self.resolve_location(loc)
        if ref is None:
            return None
        src = source_dict(loc, self) if loc and not isinstance(loc, str) else None
        return {**ref, "source": src}

    def resolve_collection_attested(self, c) -> dict | None:
        ref = self.resolve_collection(c)
        return {**ref, "source": source_dict(c, self)} if ref else None

    def resolve_manuscript_attested(self, m) -> dict | None:
        ref = self.resolve_manuscript(m)
        return {**ref, "source": source_dict(m, self)} if ref else None

    def resolve_literature_attested(self, r) -> dict | None:
        ref = self.resolve_literature(r)
        return {**ref, "source": source_dict(r, self)} if ref else None

    def resolve_work_attested(self, w) -> dict | None:
        ref = self.resolve_work(w)
        if ref is None:
            return None
        return {**ref, "source": source_dict(w, self)} if isinstance(ref, dict) else ref


def source_dict(x, registry: Registry) -> dict | None:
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
        source_type = "Druck"
    else:
        ref = registry.resolve_manuscript(doc)
        source_type = "Manuskript"
    if ref is None:
        return None
    return {"type": source_type, **{k: v for k, v in ref.items() if k != "source"}}


def labelled(x, registry: Registry) -> dict | None:
    """{label, source} for String and URL."""
    if x is None:
        return None
    label = getattr(x, "url", None) if isinstance(x, URL) else getattr(x, "value", None)
    return {"label": label, "source": source_dict(x, registry)}


def date_value(x, registry: Registry) -> dict | None:
    """{label, source} for ISO8601_2_Date."""
    if x is None:
        return None
    return {"label": x.formatted(), "source": source_dict(x, registry)}


def codelist_value(x, registry: Registry) -> dict | None:
    """{code, label, source} for CodelistValue."""
    if x is None:
        return None
    return {
        "code": getattr(x, "code", None),
        "label": getattr(x, "label", None),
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


JSON_FG_CONFORMS_TO = "http://www.opengis.net/spec/json-fg-1/0.2/conf/core"


def create_feature_collection(
    locations: dict, registry: Registry, persons: dict
) -> dict:
    """Serialize all locations as a JSON-FG FeatureCollection with events."""
    events = _compute_events(persons)
    _zero = {"births": [], "deaths": [], "places_of_effect": []}
    features = []
    for loc in locations.values():
        feature = loc.serialize_json(registry)
        feature["properties"]["events"] = events.get(feature["id"], _zero)
        features.append(feature)
    return {
        "type": "FeatureCollection",
        "conformsTo": [JSON_FG_CONFORMS_TO],
        "features": features,
    }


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


def create_life_trajectory(person, registry: Registry) -> dict:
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


def create_json_outputs(
    persons: dict,
    locations: dict,
    archives: dict,
    manuscripts: dict,
    literature: dict,
    collections: dict,
) -> tuple[list[dict], dict, list[dict], list[dict], list[dict], list[dict]]:
    """Builds the JSON-serializable website data for all object types.

    A Registry over all inputs is created first so that cross-references
    (e.g. a person's birth place or a manuscript's archive) are resolved to
    labels and links.

    Args:
        persons: HerrnhutPerson objects, keyed by their input key.
        locations: HerrnhutLocation objects, keyed by their input key.
        archives: HerrnhutArchive objects, keyed by their input key.
        manuscripts: HerrnhutManuscript objects, keyed by their input key.
        literature: HerrnhutLiterature objects, keyed by their input key.
        collections: HerrnhutCollection objects, keyed by their input key.

    Returns:
        A tuple (persons, locations, archives, manuscripts, literature,
        collections). `locations` is a JSON-FG FeatureCollection dict that
        also carries per-location birth, death and place-of-effect events
        derived from the persons; all other entries are lists of serialize_json()
        results in input order.
    """
    registry = Registry(
        persons=persons,
        locations=locations,
        archives=archives,
        manuscripts=manuscripts,
        literature=literature,
        collections=collections,
    )
    persons_out = [p.serialize_json(registry) for p in persons.values()]

    locations_out = create_feature_collection(locations, registry, persons)

    archives_out = [a.serialize_json(registry) for a in archives.values()]
    manuscripts_out = [m.serialize_json(registry) for m in manuscripts.values()]
    literature_out = [l.serialize_json(registry) for l in literature.values()]
    collections_out = [c.serialize_json(registry) for c in collections.values()]

    return (
        persons_out,
        locations_out,
        archives_out,
        manuscripts_out,
        literature_out,
        collections_out,
    )
