"""Serialize parsed Herrnhut objects to RDF (Turtle) as CIDOC CRM 7.1.3
(with CRMgeo for place geometries); see the ontology/ folder.

Modelling principles
--------------------
* Facts about persons are modelled as events (E67 Birth, E69 Death, E85
  Joining, E7 Activity, E65 Creation) in which the person participates.
* Attestation: every event is linked to its source document(s) with
  P70i_is_documented_in. If the parts of an event (e.g. date and place) are
  documented by different sources, all sources are linked and a P3_has_note
  on the event states which source covers which part.
* Non-event facts that can carry a source (appellations) are linked to their
  source with P70i_is_documented_in directly.
* Dates are E52_Time-Span with P82a/P82b bounds (xsd:date, widest interval
  allowed by the precision); the original ISO 8601-2 string is kept in
  P3_has_note on the time-span.
* Vocabulary (E55_Type, E74_Group) is minted under res:type/... and
  res:group/....
* owl:sameAs links and "mentioned in" (P67) are plain triples, as they cannot
  carry a P70i link.
"""

from __future__ import annotations

import calendar
import re
from datetime import date
from urllib.parse import quote

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SKOS, XSD

CRM = Namespace("http://www.cidoc-crm.org/cidoc-crm/")
CRMGEO = Namespace("http://www.cidoc-crm.org/extensions/crmgeo/")
GEO = Namespace("http://www.opengis.net/ont/geosparql#")
REL = Namespace("http://purl.org/vocab/relationship/")
RES = Namespace(
    "https://github.com/rue-a/naturforschung_und_protestantische_mission/resource/"
)

# Codes in "Zugehörigkeit Herrnhuter Brüdergemeine" starting with this prefix
# indicate that the person joined the Herrnhuter Brüdergemeine.
_MORAVIAN_MEMBER_PREFIX = "ja"

MORAVIANS = RES["group_moravians"]
TYPE_LITERATURE = RES["type_literature"]
TYPE_MANUSCRIPT = RES["type_manuscript"]
TYPE_WEB_SOURCE = RES["type_web-source"]
TYPE_CONTACT = RES["type_contact"]
TYPE_BOTANICAL_WORK = RES["type_work_of_botanical_relevance"]
TYPE_NON_BOTANICAL_WORK = RES["type_work_without_botanical_relevance"]
TYPE_MORAVIAN_RELATION = RES["type_moravian-relation"]


# ---------------------------------------------------------------- basics


def _new_graph() -> Graph:
    g = Graph()
    g.bind("crm", CRM)
    g.bind("crmgeo", CRMGEO)
    g.bind("geo", GEO)
    g.bind("rel", REL)
    g.bind("res", RES)
    g.bind("rdf", RDF)
    g.bind("rdfs", RDFS)
    g.bind("owl", OWL)
    g.bind("skos", SKOS)
    g.bind("xsd", XSD)
    return g


def _slug(text: str) -> str:
    return quote(re.sub(r"\s+", "-", text.strip().lower()), safe="")


def _concept(g: Graph, uri: URIRef, label: str, broader: URIRef | None = None):
    """Mint an E55_Type with a German label (and optional broader type)."""
    g.add((uri, RDF.type, CRM.E55_Type))
    g.add((uri, RDFS.label, Literal(label, lang="de")))
    if broader is not None:
        g.add((uri, CRM.P127_has_broader_term, broader))
    return uri


def _vocabulary(g: Graph) -> None:
    g.add((MORAVIANS, RDF.type, CRM.E74_Group))
    g.add((MORAVIANS, RDFS.label, Literal("Herrnhuter Brüdergemeine", lang="de")))
    for uri, label in (
        (TYPE_LITERATURE, "Literatur"),
        (TYPE_MANUSCRIPT, "Manuskript"),
        (TYPE_WEB_SOURCE, "Webquelle"),
        (TYPE_CONTACT, "Kontakt"),
        (TYPE_MORAVIAN_RELATION, "Beziehung zur Brüdergemeine"),
    ):
        _concept(g, uri, label)
    for uri, label in (
        (TYPE_BOTANICAL_WORK, "Work of botanical relevance"),
        (TYPE_NON_BOTANICAL_WORK, "Work without botanical relevance"),
    ):
        g.add((uri, RDF.type, CRM.E55_Type))
        g.add((uri, RDFS.label, Literal(label, lang="en")))


# ------------------------------------------------------------ attestation


def _source_resource(g: Graph, attestable) -> URIRef | None:
    """Resolve `.source` of an attestable (ReferenceDocument wrapping a URL,
    LiteratureID or ManuscriptID) to an E31_Document. None if no source."""
    source = getattr(attestable, "source", None) if attestable is not None else None
    doc = getattr(source, "document", None)
    if doc is None:
        return None
    url = getattr(doc, "url", None)
    if url:
        node = URIRef(url)
        g.add((node, RDF.type, CRM.E31_Document))
        g.add((node, CRM.P2_has_type, TYPE_WEB_SOURCE))
        return node
    doc_id = getattr(doc, "id", None)
    if not doc_id:
        return None
    node = RES[doc_id]
    g.add((node, RDF.type, CRM.E31_Document))
    g.add(
        (
            node,
            CRM.P2_has_type,
            TYPE_MANUSCRIPT if doc_id.startswith("M") else TYPE_LITERATURE,
        )
    )
    return node


def _short(node: URIRef) -> str:
    s = str(node)
    return s[len(str(RES)) :] if s.startswith(str(RES)) else s


def _document(g: Graph, node, parts: list[tuple[str, object]]) -> None:
    """Link `node` to the sources of all `parts` (label, attestable) with
    P70i_is_documented_in. If several distinct sources are involved, add a
    P3_has_note stating which source covers which part."""
    sourced = []
    for label, attestable in parts:
        src = _source_resource(g, attestable)
        if src is not None:
            sourced.append((label, src))
    for _, src in sourced:
        g.add((node, CRM.P70i_is_documented_in, src))
    if len({src for _, src in sourced}) > 1:
        note = "; ".join(f"{label}: {_short(src)}" for label, src in sourced)
        g.add((node, CRM.P3_has_note, Literal(note)))


# ------------------------------------------------------------- time-spans

_DATE_RE = re.compile(r"(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?")


def _bound(raw: str, end: bool) -> Literal | None:
    """Earliest (end=False) or latest (end=True) day of an ISO 8601-2 date."""
    m = _DATE_RE.fullmatch(re.sub(r"[~%?]", "", raw.strip()))
    if not m:
        return None
    year = int(m.group(1))
    month = int(m.group(2)) if m.group(2) else (12 if end else 1)
    if m.group(3):
        day = int(m.group(3))
    else:
        day = calendar.monthrange(year, month)[1] if end else 1
    try:
        return Literal(date(year, month, day).isoformat(), datatype=XSD.date)
    except ValueError:
        return None


def _add_time_span(
    g: Graph,
    event: URIRef,
    temporal_str: str | None,
    predicate: URIRef = CRM["P4_has_time-span"],
) -> None:
    """Attach an E52_Time-Span (P4, or `predicate`) with P82a/P82b bounds and
    the original string as P3_has_note to `event`."""
    if not temporal_str:
        return
    start, sep, stop = temporal_str.partition("/")
    if not sep:
        stop = start
    begin = _bound(start, end=False) if start else None
    finish = _bound(stop, end=True) if stop else None
    ts = URIRef(f"{event}_time-span")
    g.add((event, predicate, ts))
    g.add((ts, RDF.type, CRM["E52_Time-Span"]))
    if begin is not None:
        g.add((ts, CRM.P82a_begin_of_the_begin, begin))
    if finish is not None:
        g.add((ts, CRM.P82b_end_of_the_end, finish))
    g.add((ts, CRM.P3_has_note, Literal(temporal_str)))


def _temporal_string(temporal) -> str | None:
    return temporal.iso8601_2_string() if temporal else None


# ----------------------------------------------------------------- persons


def _add_vital_event(g: Graph, person: URIRef, person_id: str, kind: str, data):
    """Birth or death event with time-span, place and sources."""
    date_obj = getattr(data, "date", None)
    location = getattr(data, "location", None)
    date_str = _temporal_string(date_obj)
    location_id = getattr(location, "id", None)
    if not date_str and not location_id:
        return
    event = RES[f"{person_id}_{kind}"]
    if kind == "birth":
        g.add((event, RDF.type, CRM.E67_Birth))
        g.add((event, CRM.P98_brought_into_life, person))
    else:
        g.add((event, RDF.type, CRM.E69_Death))
        g.add((event, CRM.P100_was_death_of, person))
    _add_time_span(g, event, date_str)
    if location_id:
        g.add((event, CRM.P7_took_place_at, RES[location_id]))
    _document(g, event, [("date", date_obj), ("place", location)])


def _relation_activity(g: Graph, rel_type: URIRef, slug: str, a: str, b: str, att):
    """Symmetric relation between two persons as an E7_Activity. The URI is
    derived from the sorted pair so both directions merge into one event."""
    first, second = sorted((a, b))
    event = RES[f"activity_{slug}_{first}-{second}"]
    g.add((event, RDF.type, CRM.E7_Activity))
    g.add((event, CRM.P2_has_type, rel_type))
    g.add((event, CRM.P14_carried_out_by, RES[a]))
    g.add((event, CRM.P14_carried_out_by, RES[b]))
    _document(g, event, [("relation", att)])


def _add_person(g: Graph, person) -> None:
    person_id = getattr(person.id, "id", None)
    if not person_id:
        return
    subj = RES[person_id]
    g.add((subj, RDF.type, CRM.E21_Person))

    # Preferred name
    preferred = getattr(getattr(person, "name", None), "preferred", None)
    name_value = getattr(preferred, "value", None)
    if name_value:
        name = RES[f"{person_id}_name"]
        g.add((name, RDF.type, CRM.E41_Appellation))
        g.add((name, CRM.P190_has_symbolic_content, Literal(name_value)))
        g.add((subj, CRM.P1_is_identified_by, name))
        _document(g, name, [("name", preferred)])

    _add_vital_event(g, subj, person_id, "birth", getattr(person, "birth", None))
    _add_vital_event(g, subj, person_id, "death", getattr(person, "death", None))

    # External identifiers
    links = getattr(person, "links", None)
    for link_name in ("wikidata", "gnd", "factgrid", "bionomia", "saebi"):
        url = getattr(getattr(links, link_name, None), "url", None)
        if url:
            g.add((subj, OWL.sameAs, URIRef(url)))

    # Family relations and contacts
    relatives = getattr(person, "relatives", None)
    for spouse in getattr(relatives, "spouses", []):
        if getattr(spouse, "id", None):
            g.add((subj, REL.spouseOf, RES[spouse.id]))
            g.add((RES[spouse.id], REL.spouseOf, subj))
    for sibling in getattr(relatives, "siblings", []):
        if getattr(sibling, "id", None):
            g.add((subj, REL.siblingOf, RES[sibling.id]))
            g.add((RES[sibling.id], REL.siblingOf, subj))
    for child in getattr(relatives, "children", []):
        child_id = getattr(child, "id", None)
        if not child_id:
            continue
        child_birth = RES[f"{child_id}_birth"]
        g.add((child_birth, RDF.type, CRM.E67_Birth))
        g.add((child_birth, CRM.P11_had_participant, subj))
        _document(g, child_birth, [("parent", child)])

    contact = getattr(person, "contact", None)
    for other in list(getattr(contact, "with_moravians", [])) + list(
        getattr(contact, "with_non_moravians", [])
    ):
        if getattr(other, "id", None):
            _relation_activity(g, TYPE_CONTACT, "contact", person_id, other.id, other)

    # Relation to the Herrnhuter Brüdergemeine
    for m in getattr(person, "member_of_moravians", []):
        code = getattr(m, "encoded_value", None)
        if not code:
            continue
        label = getattr(m, "decoded_value", None)
        concept = RES[f"type_moravian-relation_{_slug(code)}"]
        _concept(g, concept, label or code, TYPE_MORAVIAN_RELATION)
        g.add((concept, SKOS.notation, Literal(code)))
        event = RES[f"{person_id}_moravian-relation_{_slug(code)}"]
        if code.startswith(_MORAVIAN_MEMBER_PREFIX):
            g.add((event, RDF.type, CRM.E85_Joining))
            g.add((event, CRM.P143_joined, subj))
            g.add((event, CRM.P144_joined_with, MORAVIANS))
        else:
            g.add((event, RDF.type, CRM.E7_Activity))
            g.add((event, CRM.P14_carried_out_by, subj))
            g.add((event, CRM.P11_had_participant, MORAVIANS))
        g.add((event, CRM.P2_has_type, concept))
        _document(g, event, [("relation", m)])

    # Botanical interests
    for focus in getattr(getattr(person, "botany", None), "focuses", []):
        label = getattr(focus, "value", None)
        if not label:
            continue
        g.add((subj, RES.P3_has_note_about_persons_botanical_interest, Literal(label)))

    # Places of effect
    for index, poe in enumerate(getattr(person, "places_of_effect", [])):
        presence = RES[f"{person_id}_presence_{index}"]
        g.add((presence, RDF.type, CRM.E93_Presence))
        g.add((presence, CRM.P195_was_a_presence_of, subj))
        place_id = getattr(getattr(poe, "place", None), "id", None)
        if place_id:
            g.add((presence, CRM.P167_was_within, RES[place_id]))
        _add_time_span(
            g,
            presence,
            _temporal_string(getattr(poe, "temporal", None)),
            CRM.P164_is_temporally_specified_by,
        )
        institution = (getattr(poe, "institution", "") or "").strip()
        if institution:
            g.add(
                (
                    presence,
                    RES.P3_has_note_about_institution_associated_with_presence,
                    Literal(institution),
                )
            )
        occupation = (getattr(poe, "occupation", "") or "").strip()
        if occupation:
            g.add(
                (
                    presence,
                    RES.P3_has_note_about_occupation_associated_with_presence,
                    Literal(occupation),
                )
            )
        _document(g, presence, [("presence", poe)])


def _add_works(g: Graph, person) -> None:
    """Authorship (E65_Creation) and mentions (P67) of a person's works."""
    person_id = getattr(person.id, "id", None)
    if not person_id:
        return
    subj = RES[person_id]

    def _relevance(doc_id: str, botanical: bool) -> None:
        g.add(
            (
                RES[doc_id],
                CRM.P2_has_type,
                TYPE_BOTANICAL_WORK if botanical else TYPE_NON_BOTANICAL_WORK,
            )
        )

    def authored(work_id, doc_id: str, botanical: bool) -> None:
        _relevance(doc_id, botanical)
        creation = RES[f"{doc_id}_creation"]
        g.add((creation, RDF.type, CRM.E65_Creation))
        g.add((creation, CRM.P94_has_created, RES[doc_id]))
        g.add((creation, CRM.P14_carried_out_by, subj))
        _document(g, creation, [("authorship", work_id)])

    def mentioned(doc_id: str, botanical: bool) -> None:
        _relevance(doc_id, botanical)
        g.add((RES[doc_id], CRM.P67_refers_to, subj))

    botany = getattr(person, "botany", None)
    for m in getattr(getattr(botany, "works", None), "manuscripts", []):
        if getattr(m, "id", None):
            authored(m, m.id, True)
    for lit in getattr(getattr(botany, "works", None), "printed", []):
        if getattr(lit, "id", None):
            authored(lit, lit.id, True)
    for work_id in getattr(
        getattr(person, "works", None), "without_botanical_context", []
    ):
        doc_id = getattr(getattr(work_id, "document", None), "id", None)
        if doc_id:
            authored(work_id, doc_id, False)

    cited = [
        (w, True)
        for w in getattr(
            getattr(botany, "citations", None), "in_botanical_works_by_others", []
        )
    ] + [
        (w, False)
        for w in getattr(
            getattr(person, "citations", None),
            "in_non_botanical_works_by_others",
            [],
        )
    ]
    for work_id, botanical in cited:
        doc_id = getattr(getattr(work_id, "document", None), "id", None)
        if doc_id:
            mentioned(doc_id, botanical)


# ------------------------------------------------- places and documents


def _add_location(g: Graph, location) -> None:
    location_id = getattr(location.id, "id", None)
    if not location_id:
        return
    subj = RES[location_id]
    g.add((subj, RDF.type, CRM.E53_Place))

    name = getattr(getattr(location, "name", None), "value", None)
    if name:
        appellation = RES[f"{location_id}_name"]
        g.add((appellation, RDF.type, CRM.E41_Appellation))
        g.add((appellation, CRM.P190_has_symbolic_content, Literal(name)))
        g.add((subj, CRM.P1_is_identified_by, appellation))

    coords = getattr(location, "coordinates", None)
    if coords:
        primitive = RES[f"{location_id}_geometry"]
        g.add((subj, RDF.type, CRMGEO.SP6_Declarative_Place))
        g.add((primitive, RDF.type, CRM.E94_Space_Primitive))
        g.add((subj, CRMGEO.Q10_place_is_defined_by, primitive))
        g.add(
            (
                primitive,
                GEO.asWKT,
                Literal(
                    f"POINT({coords['lon']} {coords['lat']})", datatype=GEO.wktLiteral
                ),
            )
        )


def _add_document(g: Graph, obj, doc_type: URIRef) -> None:
    doc_id = getattr(obj.id, "id", None)
    if not doc_id:
        return
    subj = RES[doc_id]
    g.add((subj, RDF.type, CRM.E31_Document))
    g.add((subj, CRM.P2_has_type, doc_type))
    title = getattr(getattr(obj, "title", None), "value", None)
    if title:
        title_node = RES[f"{doc_id}_title"]
        g.add((title_node, RDF.type, CRM.E35_Title))
        g.add((title_node, CRM.P190_has_symbolic_content, Literal(title)))
        g.add((subj, CRM.P102_has_title, title_node))


# ------------------------------------------------------------------ entry


def build_graph(
    persons: dict,
    locations: dict,
    literature: dict,
    manuscripts: dict,
) -> Graph:
    g = _new_graph()
    _vocabulary(g)
    for location in locations.values():
        _add_location(g, location)
    for lit in literature.values():
        _add_document(g, lit, TYPE_LITERATURE)
    for manuscript in manuscripts.values():
        _add_document(g, manuscript, TYPE_MANUSCRIPT)
    for person in persons.values():
        _add_person(g, person)
        _add_works(g, person)
    return g


def serialize_rdf(
    file_path: str,
    persons: dict,
    locations: dict,
    literature: dict,
    manuscripts: dict,
) -> None:
    graph = build_graph(persons, locations, literature, manuscripts)
    graph.serialize(destination=file_path, format="turtle")
