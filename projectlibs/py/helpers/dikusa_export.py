"""Helpers for serializing Herrnhut objects to RDF with the DIKUSA core ontology.

All Herrnhut*.serialize_dikusa(g) methods write into one shared purrdf Graph.
Source attestations ("{source}" in the Excel fields) are expressed as RDF 1.2
triple terms: the statement itself is asserted, and a reifier node points at it
via rdf:reifies and carries the provenance (see add_statement).
"""

import calendar
import re
from urllib.parse import quote

import purrdf
from purrdf.compat.rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD

from projectlibs.py.field_datatypes import (
    AttestableDatatype,
    ArchiveID,
    CollectionID,
    ID,
    ISO8601_2_Date,
    ISO8601_2_Period,
    ISO8601_2_Temporal,
    LiteratureID,
    LocationID,
    ManuscriptID,
    PersonID,
    URL,
)

CORE = Namespace("https://purl.archive.org/kompetenzwerkd/core_ontology/")
NFPM = Namespace("https://tu-dresden.de/mn/biologie/botanik/forschung/herrnhut#")
EDTFO = Namespace("https://periodo.github.io/edtf-ontology/edtfo.ttl#")

_INSTANCE_BASE = "https://tu-dresden.de/mn/biologie/botanik/forschung/herrnhut/"
PERSON = Namespace(_INSTANCE_BASE + "person/")
PLACE = Namespace(_INSTANCE_BASE + "place/")
ARCHIVE = Namespace(_INSTANCE_BASE + "archive/")
MANUSCRIPT = Namespace(_INSTANCE_BASE + "manuscript/")
LITERATURE = Namespace(_INSTANCE_BASE + "literature/")
COLLECTION = Namespace(_INSTANCE_BASE + "collection/")
GROUP = Namespace(_INSTANCE_BASE + "group/")
RELATION = Namespace(_INSTANCE_BASE + "relation/")
ATTESTATION = Namespace(_INSTANCE_BASE + "attestation/")

_NAMESPACE_BY_ID_TYPE: dict[type[ID], Namespace] = {
    PersonID: PERSON,
    LocationID: PLACE,
    ArchiveID: ARCHIVE,
    ManuscriptID: MANUSCRIPT,
    LiteratureID: LITERATURE,
    CollectionID: COLLECTION,
}

MORAVIAN_CHURCH = GROUP["Herrnhuter_Bruedergemeine"]


def new_dikusa_graph() -> Graph:
    """Creates an empty graph that only binds the prefixes used in the output."""
    g = Graph(bind_namespaces="none")
    _COUNTERS.pop(id(g), None)
    _REUSED.pop(id(g), None)
    for prefix, namespace in [
        ("", CORE),
        ("nfpm", NFPM),
        ("edtfo", EDTFO),
        ("person", PERSON),
        ("place", PLACE),
        ("archive", ARCHIVE),
        ("manuscript", MANUSCRIPT),
        ("literature", LITERATURE),
        ("collection", COLLECTION),
        ("group", GROUP),
        ("relation", RELATION),
        ("attestation", ATTESTATION),
        ("rdf", RDF),
        ("rdfs", RDFS),
        ("xsd", XSD),
    ]:
        g.bind(prefix, namespace)
    return g


# ----------------------------------------------------------------------
# Node identity
# ----------------------------------------------------------------------


def node_iri(id_obj: ID) -> URIRef:
    """IRI of the entity identified by a PersonID, LocationID, ... object."""
    return _NAMESPACE_BY_ID_TYPE[type(id_obj)][quote(id_obj.id, safe="")]


def with_id(items: list) -> list:
    """Drops ID objects (or WorkIDs wrapping one) whose field was empty after cleaning."""
    return [
        item for item in items if getattr(getattr(item, "document", item), "id", None)
    ]


def sub_node(parent: URIRef, suffix: str) -> URIRef:
    """Deterministic IRI of a helper node (name, date, relation, ...) of an entity."""
    return URIRef(f"{parent}_{suffix}")


# per graph: running numbers of helper nodes, and already created nodes by key
_COUNTERS: dict[int, dict[object, int]] = {}
_REUSED: dict[int, dict[object, URIRef]] = {}


def next_index(g: Graph, key: object) -> int:
    """Next running number (starting at 1) for `key` within graph `g`."""
    counters = _COUNTERS.setdefault(id(g), {})
    counters[key] = counters.get(key, 0) + 1
    return counters[key]


def numbered_node(g: Graph, parent: URIRef, kind: str) -> URIRef:
    """Helper node `<parent>_<kind>_<n>`, numbered per parent and kind."""
    return sub_node(parent, f"{kind}_{next_index(g, (parent, kind))}")


def lit(text: str, lang: str | None = None) -> Literal:
    return Literal(text.strip(), lang=lang) if lang else Literal(text.strip())


# ----------------------------------------------------------------------
# Statements with source attestation
# ----------------------------------------------------------------------


def _provenance_pairs(
    attested: AttestableDatatype | None,
) -> list[tuple[URIRef, object]]:
    """Provenance (predicate, object) pairs for the source of an attested field."""
    source = getattr(attested, "source", None)
    document = getattr(source, "document", None)
    if document is None:
        return []
    if isinstance(document, URL):
        return [(CORE.has_provenance_URL, Literal(document.url, datatype=XSD.anyURI))]
    return [(CORE.has_provenance_resource, node_iri(document))]


def _to_native(term):
    """Converts a compat (rdflib-style) term to the native purrdf term."""
    if isinstance(term, URIRef):
        return purrdf.NamedNode(str(term))
    if isinstance(term, Literal):
        if term.language:
            return purrdf.Literal(str(term), language=term.language)
        if term.datatype:
            return purrdf.Literal(
                str(term), datatype=purrdf.NamedNode(str(term.datatype))
            )
        return purrdf.Literal(str(term))
    raise TypeError(f"Unsupported term in triple term: {term!r}")


def _add_reifies(g: Graph, reifier, subject, predicate, obj) -> None:
    """Adds `reifier rdf:reifies <<( subject predicate obj )>>`.

    The rdflib compat layer has no triple term, so the quad is added to its
    underlying native store.
    """
    triple = purrdf.Triple(_to_native(subject), _to_native(predicate), _to_native(obj))
    g._store.add(
        purrdf.Quad(
            _to_native(reifier),
            purrdf.NamedNode(str(RDF) + "reifies"),
            triple,
            None,
        )
    )


def add_statement(
    g: Graph,
    subject: URIRef,
    predicate: URIRef,
    obj: object,
    attested: AttestableDatatype | None = None,
    annotations: list[tuple[URIRef, object]] = (),
) -> None:
    """Asserts (subject, predicate, obj) and annotates it, if there is anything to say.

    The annotations are the source of `attested` plus any explicit
    (predicate, object) pairs. They hang off a reifier that points at the
    statement as a triple term. The reifier IRI is derived from the statement,
    so annotating the same statement twice extends one reifier.
    """
    g.add((subject, predicate, obj))
    pairs = [*annotations, *_provenance_pairs(attested)]
    if not pairs:
        return
    reified = _REUSED.setdefault(id(g), {})
    key = ("reifier", subject, predicate, obj)
    if key not in reified:
        reified[key] = ATTESTATION[str(next_index(g, "reifier"))]
    reifier = reified[key]
    _add_reifies(g, reifier, subject, predicate, obj)
    g.add((reifier, RDF.type, NFPM.attestation))
    for pair_predicate, pair_object in pairs:
        g.add((reifier, pair_predicate, pair_object))


# ----------------------------------------------------------------------
# Common property groups
# ----------------------------------------------------------------------


def add_name(
    g: Graph,
    node: URIRef,
    value: str,
    preferred: bool,
    lang: str | None = None,
    attested: AttestableDatatype | None = None,
) -> None:
    created = _REUSED.setdefault(id(g), {})
    key = ("name", node, value, lang)
    if key in created:
        return
    name = numbered_node(g, node, "name")
    created[key] = name
    predicate = CORE.has_preferred_name if preferred else CORE.has_alternative_name
    add_statement(g, node, predicate, name, attested)
    g.add((name, RDF.type, CORE.name))
    g.add((name, CORE.has_name_value, lit(value, lang)))


def add_label(
    g: Graph,
    node: URIRef,
    value: str | None,
    fallback: str | None = None,
    lang: str | None = None,
) -> None:
    """Adds one rdfs:label to `node` using `value` or `fallback` if needed."""
    chosen = value if value and value.strip() else fallback
    if not chosen or not chosen.strip():
        return
    g.add((node, RDFS.label, lit(chosen, lang)))


def add_description(
    g: Graph, node: URIRef, value: str, attested: AttestableDatatype | None = None
) -> None:
    description = sub_node(node, "description")
    add_statement(g, node, CORE.has_entity_description, description, attested)
    g.add((description, RDF.type, CORE.entity_description))
    g.add((description, CORE.has_entity_description_value, lit(value)))


def add_title(g: Graph, node: URIRef, value: str) -> None:
    title = sub_node(node, "title")
    g.add((node, CORE.has_preferred_title, title))
    g.add((title, RDF.type, CORE["title"]))  # CORE.title would be str.title()
    g.add((title, CORE.has_title_value, lit(value)))


def add_comment(g: Graph, node: URIRef, value: str | None) -> None:
    if value and value.strip():
        g.add((node, CORE.has_comment, lit(value)))


def add_identifier(g: Graph, node: URIRef, id_type: URIRef, url: str | None) -> None:
    """Adds an :id node (value = last URL path segment) and the full URL as external reference."""
    if not url:
        return
    identifier = sub_node(node, f"id_{id_type.split('/')[-1].split('#')[-1]}")
    g.add((node, CORE.has_id, identifier))
    g.add((identifier, RDF.type, CORE.id))
    g.add((identifier, CORE.has_id_value, Literal(url.rstrip("/").split("/")[-1])))
    g.add((identifier, CORE.has_id_type, id_type))
    g.add((node, CORE.is_same_as_external_reference, Literal(url, datatype=XSD.anyURI)))


def add_group_node(g: Graph, name: str) -> URIRef:
    """Creates (idempotently) a plain :group node for an institution known only by name."""
    node = GROUP[re.sub(r"\W+", "_", name.strip()).strip("_")]
    g.add((node, RDF.type, CORE.group))
    add_name(g, node, name, preferred=True)
    return node


# ----------------------------------------------------------------------
# Dates
# ----------------------------------------------------------------------


def date_bounds(date: ISO8601_2_Date) -> tuple[str, str]:
    """Earliest and latest day (ISO strings) covered by a year-, month- or day-precision date.

    Uncertainty qualifiers (~, ?, %) are ignored; only the precision widens the range.
    """
    parts = [int(part) for part in date.iso8601_1_string().split("-")]
    year = parts[0]
    if len(parts) == 1:
        return f"{year:04d}-01-01", f"{year:04d}-12-31"
    month = parts[1]
    if len(parts) == 2:
        last_day = calendar.monthrange(year, month)[1]
        return f"{year:04d}-{month:02d}-01", f"{year:04d}-{month:02d}-{last_day:02d}"
    day = f"{year:04d}-{month:02d}-{parts[2]:02d}"
    return day, day


def _xsd_date(day: str) -> Literal:
    return Literal(day, datatype=XSD.date)


def _add_edtf_description(g: Graph, node: URIRef, value: str | None) -> None:
    if value and value.strip():
        g.add((node, EDTFO.hasEDTFDateTimeDescription, Literal(value.strip())))


def add_timepoint(
    g: Graph,
    node: URIRef,
    date: ISO8601_2_Date,
    attested: AttestableDatatype | None = None,
) -> None:
    earliest, latest = date_bounds(date)
    add_statement(
        g, node, CORE.has_date_earliest, _xsd_date(earliest), attested or date
    )
    add_statement(g, node, CORE.has_date_latest, _xsd_date(latest), attested or date)
    _add_edtf_description(g, node, date.iso8601_2_string())


def add_timeframe(g: Graph, node: URIRef, temporal: ISO8601_2_Temporal) -> None:
    """Adds begin/end bounds for a single date (begin earliest .. end latest) or a period."""
    if not temporal.iso8601_1_string():
        return
    if isinstance(temporal, ISO8601_2_Period):
        for date, earliest_p, latest_p in [
            (
                getattr(temporal, "start", None),
                CORE.has_begin_earliest,
                CORE.has_begin_latest,
            ),
            (
                getattr(temporal, "end", None),
                CORE.has_end_earliest,
                CORE.has_end_latest,
            ),
        ]:
            if date:
                earliest, latest = date_bounds(date)
                g.add((node, earliest_p, _xsd_date(earliest)))
                g.add((node, latest_p, _xsd_date(latest)))
                _add_edtf_description(g, node, date.iso8601_2_string())
    else:
        earliest, latest = date_bounds(temporal)
        g.add((node, CORE.has_begin_earliest, _xsd_date(earliest)))
        g.add((node, CORE.has_end_latest, _xsd_date(latest)))
        _add_edtf_description(g, node, temporal.iso8601_2_string())


def add_existence_change(
    g: Graph, node: URIRef, begin: bool, wikidata_datetime: str | None
) -> None:
    """Adds a begin/end of existence from a Wikidata datetime string such as '+1722-06-17T00:00:00Z'."""
    match = re.match(r"^\+?(\d{4}-\d{2}-\d{2})", wikidata_datetime or "")
    if not match:
        return
    kind = "begin" if begin else "end"
    change = sub_node(node, f"{kind}_of_existence")
    g.add((node, CORE[f"has_{kind}_of_existence"], change))
    g.add((change, RDF.type, CORE[f"{kind}_of_existence"]))
    g.add((change, CORE.has_begin_earliest, _xsd_date(match.group(1))))
    g.add((change, CORE.has_end_latest, _xsd_date(match.group(1))))
    _add_edtf_description(g, change, match.group(1))


# ----------------------------------------------------------------------
# Relations between persons
# ----------------------------------------------------------------------


def add_person_relation(
    g: Graph,
    relation_type: URIRef,
    first: URIRef,
    second: URIRef,
    first_role: URIRef | None = None,
    second_role: URIRef | None = None,
    attested: AttestableDatatype | None = None,
) -> None:
    """Adds a :person_person_relation shared by both persons.

    The relation node is named after the (sorted) pair, so it is the same node
    whichever of the two persons lists the other one.
    """
    ids = sorted(str(person).rsplit("/", 1)[-1] for person in (first, second))
    relation = RELATION[f"{relation_type.split('#')[-1]}_{ids[0]}_{ids[1]}"]
    g.add((relation, RDF.type, CORE.person_person_relation))
    add_statement(
        g, relation, CORE.has_person_person_relation_type, relation_type, attested
    )
    for person, role in [(first, first_role), (second, second_role)]:
        role_annotation = [(CORE.has_person_person_relation_role, role)] if role else []
        add_statement(
            g, person, CORE.has_person_relation, relation, annotations=role_annotation
        )
