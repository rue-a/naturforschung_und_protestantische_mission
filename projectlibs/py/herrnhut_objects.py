import json
import re
import warnings
from abc import ABC, abstractmethod
from collections.abc import Callable
from functools import partial

from purrdf.compat.rdflib import RDF, XSD, Graph, Literal, URIRef

from projectlibs.py.field_datatypes import (
    URL,
    ArchiveID,
    CodelistValue,
    CollectionID,
    ISO8601_2_Date,
    LanguageTaggedString,
    LiteratureID,
    LocationID,
    ManuscriptID,
    PersonID,
    PlaceOfEffect,
    String,
    WorkID,
)
from projectlibs.py.helpers import dikusa_export, website_export
from projectlibs.py.helpers.wikidata_utils import (
    fetch_location_data_from_wikidata,
    fetch_person_data_from_wikipedia,
)

# Wikidata entity URLs, e.g. 'https://www.wikidata.org/wiki/Q2079'. Excludes
# extra query strings or fragments (e.g. the '?wprov=srpw1_0' tracking
# parameter Wikidata adds to shared links), since those break downstream QID
# extraction for SPARQL queries.
WIKIDATA_URL_PATTERN = r"https?://(www\.)?wikidata\.org/(wiki|entity)/Q\d+"


class HerrnhutObject(ABC):
    @abstractmethod
    def _parse_input(self):
        pass

    @abstractmethod
    def enrich(self, cache_path: str, rewrite_cache: bool = False):
        pass

    @abstractmethod
    def serialize_json(self, registry=None):
        pass

    @abstractmethod
    def serialize_dikusa(self, g: Graph) -> URIRef:
        """Adds this object to graph g as DIKUSA core ontology triples and returns its IRI."""

    def __init__(self, raw_input: dict):
        self._errors: list[
            tuple[str, str, str]
        ] = []  # (column, raw_field, error_message)
        self._input_data = raw_input
        self._parse_input()

    def _parse_field(
        self, column: str, parser: Callable, is_list: bool = False
    ) -> object | list:
        if is_list:
            return self._parse_list_field(column, parser)
        return self._parse_singleton_field(column, parser)

    def _parse_singleton_field(self, column: str, parser: Callable) -> object:
        raw = self._input_data[column]
        try:
            return parser(raw)
        except (ValueError, KeyError) as e:
            self._errors.append((column, raw, str(e)))
            return None

    def _parse_list_field(self, column: str, parser: Callable) -> list:
        raw = self._input_data[column]
        results = []
        error_msgs = []

        for el in raw.split("|"):
            if not el.strip():
                continue
            try:
                results.append(parser(el))
            except (ValueError, KeyError) as e:
                error_msgs.append(str(e))

        if error_msgs:
            joined = "\n- ".join(error_msgs)
            self._errors.append(
                (
                    column,
                    raw,
                    f"The following values in this list field caused errors:\n- {joined}",
                )
            )

        return results


class HerrnhutPerson(HerrnhutObject):
    def _other_person_id(self, raw: str, **kwargs) -> PersonID:
        """Parses a PersonID that must refer to a person other than this one."""
        person_id = PersonID(raw, **kwargs)
        own_id = getattr(self.id, "id", None)
        if own_id and person_id.id == own_id:
            raise ValueError("A person cannot be related to themselves.")
        return person_id

    def _parse_input(self):
        self.id = self._parse_field("ID", PersonID)

        self.visible = self._parse_field(
            "Übernahme in Personenlexikon",
            partial(CodelistValue, codelist={"ja": True, "nein": False}),
        )

        self.name_preferred = self._parse_field("Name - Vorzugsname", String)
        self.name_surname = self._parse_field("Name - Nachname(n)", String)
        self.name_birth_name = self._parse_field("Name - Geburtsname(n)", String)
        self.name_given_name = self._parse_field("Name - Vorname(n)", String)
        self.name_affixes = self._parse_field(
            "Name - Namenszusatz", String, is_list=True
        )
        self.name_notes = self._parse_field("Name - Anmerkungen", String)

        self.relatives_siblings = self._parse_field(
            "Angehörige - Geschwister", self._other_person_id, is_list=True
        )
        self.relatives_spouses = self._parse_field(
            "Angehörige - Ehepartner", self._other_person_id, is_list=True
        )
        self.relatives_children = self._parse_field(
            "Angehörige - Kinder", self._other_person_id, is_list=True
        )
        self.relatives_notes = self._parse_field("Angehörige - Anmerkungen", String)

        self.link_wikidata = self._parse_field(
            "Links - Wikidata",
            partial(URL, pattern=WIKIDATA_URL_PATTERN),
        )
        self.link_gnd = self._parse_field("Links - GND", URL)
        self.link_factgrid = self._parse_field("Links - FactGrid", URL)
        self.link_bionomia = self._parse_field("Links - Bionomia", URL)
        self.link_saebi = self._parse_field("Links - Säbi", URL)

        self.member_of_moravians = self._parse_field(
            "Zugehörigkeit Herrnhuter Brüdergemeine",
            partial(
                CodelistValue,
                codelist={
                    "ja-a": "qua Geburt und Erziehung, in einer Herrnhuter Gemeinschaft bzw. von Herrnhuter Eltern geboren und aufgewachsen",
                    "ja-b": "als Erwachsene aufgenommen, z.B. Konvertitien oder Missionierte",
                    "ja-c": "Übernahme von kirchlichen Ämtern innerhalb der Brüdergemeine",
                    "ja-d": "Übernahme von Ämtern im Erziehungswesen der Brüdergemeine",
                    "nein-a": "ausgetreten",
                    "nein-b": "aber wichtig im Netzwerk",
                    "nein-c": "um Verwechslung auszuschließen",
                    "unbekannt": "Zugehörigkeit kann nicht ausgeschlossen werden.",
                },
            ),
            is_list=True,
        )

        self.birth_date = self._parse_field(
            "Geburt - Datum",
            partial(ISO8601_2_Date, require_source=True),
        )
        self.birth_date_notes = self._parse_field(
            "Geburt - Datum - Anmerkungen",
            String,
        )
        self.birth_location = self._parse_field(
            "Geburt - Ort",
            partial(LocationID, require_source=True),
        )
        self.birth_location_notes = self._parse_field(
            "Geburt - Ort - Anmerkungen",
            String,
        )

        self.death_date = self._parse_field(
            "Tod - Datum",
            partial(ISO8601_2_Date, require_source=True),
        )
        self.death_date_notes = self._parse_field("Tod - Datum - Anmerkungen", String)
        self.death_location = self._parse_field(
            "Tod - Ort",
            partial(LocationID, require_source=True),
        )
        self.death_location_notes = self._parse_field("Tod - Ort - Anmerkungen", String)

        self.places_of_effect = self._parse_field(
            "Wirkungsorte", partial(PlaceOfEffect, require_source=True), is_list=True
        )

        self.moravian_curriculum_vitae = self._parse_field(
            "Herrnhuter Lebenslauf", WorkID, is_list=True
        )

        self.contact_with_moravians = self._parse_field(
            "Kontakt - Mit Herrnhutern",
            partial(self._other_person_id, require_source=True),
            is_list=True,
        )
        self.contact_with_non_moravians = self._parse_field(
            "Kontakt - Mit Nicht-Herrnhutern",
            partial(self._other_person_id, require_source=True),
            is_list=True,
        )

        self.botany_focuses = self._parse_field("Botanik - Foki", String, is_list=True)

        self.botany_contribution_to_collections_object_evidence = self._parse_field(
            "Botanik - Beitrag zu Sammlungen (Objektnachweis)",
            partial(CollectionID, require_source=True),
            is_list=True,
        )
        self.botany_contribution_to_collections_database_evidence = self._parse_field(
            "Botanik - Beitrag zu Sammlungen (Datenbanknachweis)",
            partial(CollectionID, require_source=True),
            is_list=True,
        )
        self.botany_contribution_to_collections_literature_evidence = self._parse_field(
            "Botanik - Beitrag zu Sammlungen (Literaturnachweis)",
            partial(CollectionID, require_source=True),
            is_list=True,
        )
        self.botany_contribution_to_collections_notes = self._parse_field(
            "Botanik - Beitrag zu Sammlungen - Anmerkungen",
            String,
        )

        self.botany_works_manuscripts = self._parse_field(
            "Botanik - Manuskripte der Person", ManuscriptID, is_list=True
        )
        self.botany_works_printed = self._parse_field(
            "Botanik - Druckwerke der Person", LiteratureID, is_list=True
        )

        self.botany_citations_in_botanical_works_by_others = self._parse_field(
            "Botanik - Erwähnungen der Person in Werken mit botanischen Kontext durch Andere",
            WorkID,
            is_list=True,
        )

        self.works_without_botanical_context = self._parse_field(
            "Wichtige Werke der Person ohne botanischen Kontext",
            WorkID,
            is_list=True,
        )

        self.citations_in_non_botanical_works_by_others = self._parse_field(
            "Erwähnungen der Person in Werken ohne botanischen Kontext durch Andere",
            WorkID,
            is_list=True,
        )

    def enrich(self, cache_path: str, rewrite_cache: bool = False):
        """Enrich person links (gnd, factgrid, bionomia, saebi) from Wikidata.
        Only fills fields that are currently empty; never overwrites.
        """
        wikidata_url = getattr(self.link_wikidata, "url", None)
        if not wikidata_url:
            return
        try:
            data = fetch_person_data_from_wikipedia(
                wikidata_url, cache_path, rewrite_cache=rewrite_cache
            )
        except Exception as e:
            warnings.warn(
                f"Wikidata enrichment failed for person {self.id} ({wikidata_url}): {e}"
            )
            return

        for field in ("gnd", "factgrid", "bionomia", "saebi"):
            if not data[field] or getattr(self, f"link_{field}"):
                continue
            try:
                setattr(self, f"link_{field}", URL(data[field]))
            except (ValueError, KeyError) as e:
                warnings.warn(
                    f"Wikidata enrichment of '{field}' failed for person {self.id} "
                    f"({data[field]}): {e}"
                )

    def serialize_dikusa(self, g: Graph) -> URIRef:
        """Adds this person and everything attached to it to graph g.

        Births, deaths, places of effect, relatives, contacts and Moravian
        memberships become helper nodes of the core ontology; botanical
        relations use the nfpm extension. Cross-references to other entities
        are plain IRIs; those entities are written by their own serialize_dikusa.

        Args:
            g: Graph to add the triples to.

        Returns:
            The IRI of the person node.
        """
        node = dikusa_export.node_iri(self.id)
        g.add((node, RDF.type, dikusa_export.CORE.person))
        dikusa_export.add_label(
            g,
            node,
            getattr(self.name_preferred, "value", None),
            fallback=getattr(self.id, "id", None),
        )

        # names (surname, given name and affixes have no counterpart in the core ontology)
        preferred = getattr(self.name_preferred, "value", None)
        if preferred:
            dikusa_export.add_name(
                g, node, preferred, True, attested=self.name_preferred
            )
        birth_name = getattr(self.name_birth_name, "value", None)
        if birth_name:
            dikusa_export.add_name(
                g, node, birth_name, False, attested=self.name_birth_name
            )
        dikusa_export.add_comment(g, node, getattr(self.name_notes, "value", None))

        # external identifiers
        for field, id_type in [
            ("wikidata", dikusa_export.CORE.wikidata),
            ("gnd", dikusa_export.CORE.gnd),
            ("factgrid", dikusa_export.NFPM.factgrid),
            ("bionomia", dikusa_export.NFPM.bionomia),
            ("saebi", dikusa_export.NFPM.saebi),
        ]:
            dikusa_export.add_identifier(
                g, node, id_type, getattr(getattr(self, f"link_{field}"), "url", None)
            )

        self._add_life_state_change(
            g,
            node,
            dikusa_export.CORE.has_birth,
            "birth",
            self.birth_date,
            self.birth_date_notes,
            self.birth_location,
            self.birth_location_notes,
        )
        self._add_life_state_change(
            g,
            node,
            dikusa_export.CORE.has_death,
            "death",
            self.death_date,
            self.death_date_notes,
            self.death_location,
            self.death_location_notes,
        )

        for i, poe in enumerate(self.places_of_effect, start=1):
            if not getattr(getattr(poe, "place", None), "id", None):
                continue
            relation = dikusa_export.sub_node(node, f"place_of_effect_{i}")
            g.add((relation, RDF.type, dikusa_export.CORE.person_place_relation))
            g.add((node, dikusa_export.CORE.has_place_relation, relation))
            g.add(
                (
                    dikusa_export.node_iri(poe.place),
                    dikusa_export.CORE.has_person_relation,
                    relation,
                )
            )
            dikusa_export.add_statement(
                g,
                relation,
                dikusa_export.CORE.has_person_place_relation_type,
                dikusa_export.NFPM.place_of_effect,
                attested=poe,
            )
            dikusa_export.add_timeframe(g, relation, poe.temporal)
            if poe.institution.strip():
                group = dikusa_export.add_group_node(g, poe.institution)
                g.add((relation, dikusa_export.NFPM.has_institution, group))
            if poe.occupation.strip():
                g.add(
                    (
                        relation,
                        dikusa_export.NFPM.has_occupation_label,
                        dikusa_export.lit(poe.occupation, None),
                    )
                )

        for i, membership in enumerate(self.member_of_moravians, start=1):
            relation = dikusa_export.sub_node(node, f"moravian_membership_{i}")
            g.add((dikusa_export.MORAVIAN_CHURCH, RDF.type, dikusa_export.CORE.group))
            dikusa_export.add_name(
                g, dikusa_export.MORAVIAN_CHURCH, "Herrnhuter Brüdergemeine", True
            )
            g.add((relation, RDF.type, dikusa_export.CORE.person_group_relation))
            g.add((node, dikusa_export.CORE.has_group_relation, relation))
            g.add(
                (
                    dikusa_export.MORAVIAN_CHURCH,
                    dikusa_export.CORE.has_person_relation,
                    relation,
                )
            )
            dikusa_export.add_statement(
                g,
                relation,
                dikusa_export.CORE.has_person_group_relation_type,
                dikusa_export.NFPM.moravian_membership,
                attested=membership,
            )
            dikusa_export.add_comment(
                g, relation, f"{membership.code}: {membership.label}"
            )

        # relatives and contacts: (person IDs, relation type, role of this person, role of the other)
        for others, relation_type, own_role, other_role in [
            (self.relatives_siblings, dikusa_export.NFPM.sibling, None, None),
            (self.relatives_spouses, dikusa_export.NFPM.spouse, None, None),
            (
                self.relatives_children,
                dikusa_export.NFPM.parent_child,
                dikusa_export.NFPM.parent,
                dikusa_export.NFPM.child,
            ),
            (self.contact_with_moravians, dikusa_export.NFPM.contact, None, None),
            (self.contact_with_non_moravians, dikusa_export.NFPM.contact, None, None),
        ]:
            for other in dikusa_export.with_id(others):
                dikusa_export.add_person_relation(
                    g,
                    relation_type,
                    node,
                    dikusa_export.node_iri(other),
                    own_role,
                    other_role,
                    other,
                )
        dikusa_export.add_comment(g, node, getattr(self.relatives_notes, "value", None))

        # botany
        for focus in self.botany_focuses:
            g.add(
                (
                    node,
                    dikusa_export.NFPM.has_botanical_focus,
                    dikusa_export.lit(focus.value, None),
                )
            )
        for collections, evidence_type in [
            (
                self.botany_contribution_to_collections_object_evidence,
                dikusa_export.NFPM.object_evidence,
            ),
            (
                self.botany_contribution_to_collections_database_evidence,
                dikusa_export.NFPM.database_evidence,
            ),
            (
                self.botany_contribution_to_collections_literature_evidence,
                dikusa_export.NFPM.literature_evidence,
            ),
        ]:
            for collection in dikusa_export.with_id(collections):
                dikusa_export.add_statement(
                    g,
                    node,
                    dikusa_export.NFPM.contributed_to_collection,
                    dikusa_export.node_iri(collection),
                    attested=collection,
                    annotations=[
                        (
                            dikusa_export.NFPM.has_contribution_evidence_type,
                            evidence_type,
                        )
                    ],
                )
        dikusa_export.add_comment(
            g,
            node,
            getattr(self.botany_contribution_to_collections_notes, "value", None),
        )

        # works written by the person: the work points to its author
        for works, botanical in [
            ([*self.botany_works_manuscripts, *self.botany_works_printed], True),
            (self.works_without_botanical_context, False),
        ]:
            for work in dikusa_export.with_id(works):
                work_node = dikusa_export.node_iri(getattr(work, "document", work))
                author = dikusa_export.numbered_node(g, work_node, "author")
                g.add((work_node, dikusa_export.CORE.has_author, author))
                g.add((author, RDF.type, dikusa_export.CORE.author))
                dikusa_export.add_statement(
                    g, author, dikusa_export.CORE.has_author_value, node, attested=work
                )
                g.add(
                    (
                        work_node,
                        dikusa_export.NFPM.has_botanical_context,
                        Literal(botanical),
                    )
                )

        for work in dikusa_export.with_id(self.moravian_curriculum_vitae):
            dikusa_export.add_statement(
                g,
                node,
                dikusa_export.NFPM.has_moravian_curriculum_vitae,
                dikusa_export.node_iri(work.document),
                attested=work,
            )

        # mentions of the person in works by others
        for works, botanical in [
            (self.botany_citations_in_botanical_works_by_others, True),
            (self.citations_in_non_botanical_works_by_others, False),
        ]:
            for work in dikusa_export.with_id(works):
                work_node = dikusa_export.node_iri(work.document)
                citation = dikusa_export.numbered_node(g, node, "citation")
                g.add((citation, RDF.type, dikusa_export.CORE.citation))
                g.add((citation, dikusa_export.CORE.has_citation_resource, work_node))
                g.add(
                    (
                        work_node,
                        dikusa_export.NFPM.has_botanical_context,
                        Literal(botanical),
                    )
                )
                dikusa_export.add_statement(
                    g, node, dikusa_export.CORE.has_citation, citation, attested=work
                )

        return node

    @staticmethod
    def _add_life_state_change(
        g: Graph,
        person: URIRef,
        predicate: URIRef,
        kind: str,
        date_obj,
        date_notes,
        location,
        location_notes,
    ) -> None:
        """Adds a birth or death node with place, date and notes, if the person has any of them."""
        date = getattr(date_obj, "date", None)
        place = getattr(location, "id", None)
        if not (date or place):
            return
        change = dikusa_export.sub_node(person, kind)
        g.add((person, predicate, change))
        g.add((change, RDF.type, dikusa_export.CORE.life_state_change))
        if place:
            dikusa_export.add_statement(
                g,
                change,
                dikusa_export.CORE.has_place,
                dikusa_export.node_iri(location),
                attested=location,
            )
        if date:
            dikusa_export.add_timepoint(g, change, date_obj)
        dikusa_export.add_comment(g, change, getattr(date_notes, "value", None))
        dikusa_export.add_comment(g, change, getattr(location_notes, "value", None))

    def serialize_json(self, registry=None):
        r = registry
        person_id = getattr(self.id, "id", None)

        def _preferred_name():
            d = website_export.labelled(self.name_preferred, r)
            if d and d.get("label"):
                return d
            label = f"[fallback value: {person_id}]"
            return {"label": label, "source": d.get("source") if d else None}

        def _loc_no_source(loc_id_or_str):
            """Resolve a location ref and strip source (used in places_of_effect)."""
            ref = r.resolve_location(loc_id_or_str) if r else None
            return {k: v for k, v in ref.items() if k != "source"} if ref else None

        return {
            "id": person_id,
            "visible": getattr(self.visible, "label", None),
            "name": {
                "preferred": _preferred_name(),
                "surname": website_export.labelled(self.name_surname, r),
                "birth_name": website_export.labelled(self.name_birth_name, r),
                "given_name": website_export.labelled(self.name_given_name, r),
                "affixes": [
                    website_export.labelled(affix, r) for affix in self.name_affixes
                ]
                if self.name_affixes
                else None,
                "notes": getattr(self.name_notes, "value", None),
            },
            "member_of_moravians": [
                website_export.codelist_value(m, r) for m in self.member_of_moravians
            ],
            "birth": {
                "date": {
                    **website_export.date_value(self.birth_date, r),
                    "notes": getattr(self.birth_date_notes, "value", None),
                }
                if self.birth_date
                else None,
                "location": {
                    **(r.resolve_location_attested(self.birth_location) or {}),
                    "notes": getattr(self.birth_location_notes, "value", None),
                }
                if r and self.birth_location
                else None,
            },
            "death": {
                "date": {
                    **website_export.date_value(self.death_date, r),
                    "notes": getattr(self.death_date_notes, "value", None),
                }
                if self.death_date
                else None,
                "location": {
                    **(r.resolve_location_attested(self.death_location) or {}),
                    "notes": getattr(self.death_location_notes, "value", None),
                }
                if r and self.death_location
                else None,
            },
            "places_of_effect": [
                {
                    "temporal": {
                        "label": poe.temporal.formatted()
                        if getattr(poe, "temporal", None)
                        else None
                    },
                    "location": _loc_no_source(poe.place)
                    if getattr(poe, "place", None)
                    else None,
                    "institution": {
                        "label": (getattr(poe, "institution", "") or "").strip() or None
                    },
                    "occupation": {
                        "label": (getattr(poe, "occupation", "") or "").strip() or None
                    },
                    "source": website_export.source_dict(poe, r),
                }
                for poe in self.places_of_effect
            ],
            "moravian_curriculum_vitae": [
                r.resolve_work_attested(w) for w in self.moravian_curriculum_vitae
            ]
            if r
            else [],
            "relatives": {
                "siblings": [
                    r.resolve_person_attested(p) for p in self.relatives_siblings
                ]
                if r
                else [],
                "spouses": [
                    r.resolve_person_attested(p) for p in self.relatives_spouses
                ]
                if r
                else [],
                "children": [
                    r.resolve_person_attested(p) for p in self.relatives_children
                ]
                if r
                else [],
                "notes": getattr(self.relatives_notes, "value", None),
            },
            "contact": {
                "with_moravians": [
                    r.resolve_person_attested(p) for p in self.contact_with_moravians
                ]
                if r
                else [],
                "with_non_moravians": [
                    r.resolve_person_attested(p)
                    for p in self.contact_with_non_moravians
                ]
                if r
                else [],
            },
            "botany": {
                "focuses": [website_export.labelled(f, r) for f in self.botany_focuses],
                "contribution_to_collections": {
                    "object_evidence": [
                        r.resolve_collection_attested(c)
                        for c in self.botany_contribution_to_collections_object_evidence
                    ]
                    if r
                    else [],
                    "database_evidence": [
                        r.resolve_collection_attested(c)
                        for c in self.botany_contribution_to_collections_database_evidence
                    ]
                    if r
                    else [],
                    "literature_evidence": [
                        r.resolve_collection_attested(c)
                        for c in self.botany_contribution_to_collections_literature_evidence
                    ]
                    if r
                    else [],
                    "notes": getattr(
                        self.botany_contribution_to_collections_notes, "value", None
                    ),
                },
                "works": {
                    "manuscripts": [
                        r.resolve_manuscript_attested(m)
                        for m in self.botany_works_manuscripts
                    ]
                    if r
                    else [],
                    "printed": [
                        r.resolve_literature_attested(lit)
                        for lit in self.botany_works_printed
                    ]
                    if r
                    else [],
                },
                "citations": {
                    "in_botanical_works_by_others": [
                        r.resolve_work_attested(w)
                        for w in self.botany_citations_in_botanical_works_by_others
                    ]
                    if r
                    else [],
                },
            },
            "works": {
                "without_botanical_context": [
                    r.resolve_work_attested(w)
                    for w in self.works_without_botanical_context
                ]
                if r
                else [],
            },
            "citations": {
                "in_non_botanical_works_by_others": [
                    r.resolve_work_attested(w)
                    for w in self.citations_in_non_botanical_works_by_others
                ]
                if r
                else [],
            },
            "links": {
                "wikidata": website_export.labelled(self.link_wikidata, r),
                "gnd": website_export.labelled(self.link_gnd, r),
                "factgrid": website_export.labelled(self.link_factgrid, r),
                "bionomia": website_export.labelled(self.link_bionomia, r),
                "saebi": website_export.labelled(self.link_saebi, r),
            },
            "life_trajectory": website_export.create_life_trajectory(self, r)
            if r
            else None,
        }


class HerrnhutArchive(HerrnhutObject):
    def _parse_input(self):
        self.id = self._parse_field("ID", ArchiveID)
        self.name = self._parse_field("Name", String)
        self.abbreviations = self._parse_field("Abkürzungen", String, is_list=True)
        self.link = self._parse_field("Link", URL)

    def enrich(self, cache_path: str, rewrite_cache: bool = False):
        raise NotImplementedError

    def serialize_dikusa(self, g: Graph) -> URIRef:
        node = dikusa_export.node_iri(self.id)
        g.add((node, RDF.type, dikusa_export.NFPM.archive))
        dikusa_export.add_label(
            g,
            node,
            getattr(self.name, "value", None),
            fallback=getattr(self.id, "id", None),
        )
        dikusa_export.add_name(g, node, getattr(self.name, "value", ""), True)
        for abbreviation in self.abbreviations:
            g.add(
                (node, dikusa_export.NFPM.has_abbreviation, Literal(abbreviation.value))
            )
        url = getattr(self.link, "url", None)
        if url:
            g.add(
                (
                    node,
                    dikusa_export.NFPM.has_website,
                    Literal(url, datatype=XSD.anyURI),
                )
            )
        return node

    def serialize_json(self, registry=None):
        return {
            "id": getattr(self.id, "id", None),
            "name": getattr(self.name, "value", None),
            "abbreviations": [getattr(a, "value", None) for a in self.abbreviations],
            "link": getattr(self.link, "url", None),
        }


class HerrnhutManuscript(HerrnhutObject):
    def _parse_input(self):
        self.id = self._parse_field("ID", ManuscriptID)
        self.archive = self._parse_field("Archiv", ArchiveID)
        self.signature = self._parse_field("Signatur", String)
        self.title = self._parse_field("Titel", String)
        self.permalink = self._parse_field("Permalink", URL)
        self.description = self._parse_field("Beschreibung", String)
        self.wikidata_id = self._parse_field("Wikidata ID", String)

    def enrich(self, cache_path: str, rewrite_cache: bool = False):
        raise NotImplementedError

    def serialize_dikusa(self, g: Graph) -> URIRef:
        node = dikusa_export.node_iri(self.id)
        g.add((node, RDF.type, dikusa_export.CORE.physical_work))
        dikusa_export.add_label(
            g,
            node,
            getattr(self.title, "value", None),
            fallback=getattr(self.id, "id", None),
        )
        title = getattr(self.title, "value", None)
        if title:
            dikusa_export.add_title(g, node, title)
        description = getattr(self.description, "value", None)
        if description:
            dikusa_export.add_description(g, node, description)
        signature = getattr(self.signature, "value", None)
        if signature:
            g.add((node, dikusa_export.NFPM.has_signature, Literal(signature)))
        if getattr(self.archive, "id", None):
            g.add(
                (
                    node,
                    dikusa_export.NFPM.is_held_by,
                    dikusa_export.node_iri(self.archive),
                )
            )
        url = getattr(self.permalink, "url", None)
        if url:
            g.add(
                (
                    node,
                    dikusa_export.CORE.is_same_as_external_reference,
                    Literal(url, datatype=XSD.anyURI),
                )
            )
        wikidata_id = getattr(self.wikidata_id, "value", None)
        if wikidata_id:
            dikusa_export.add_identifier(
                g,
                node,
                dikusa_export.CORE.wikidata,
                f"https://www.wikidata.org/wiki/{wikidata_id}",
            )
        return node

    def serialize_json(self, registry=None):
        return {
            "id": getattr(self.id, "id", None),
            "archive": registry.resolve_archive(self.archive)
            if registry
            else getattr(self.archive, "id", None),
            "signature": getattr(self.signature, "value", None),
            "title": getattr(self.title, "value", None),
            "permalink": getattr(self.permalink, "url", None),
            "description": getattr(self.description, "value", None),
            "wikidata_id": getattr(self.wikidata_id, "value", None),
        }


class HerrnhutLiterature(HerrnhutObject):
    def _parse_input(self):
        self.id = self._parse_field("ID", LiteratureID)
        self.title = self._parse_field("Titel", String)
        self.permalink = self._parse_field("Permalink", URL)
        self.description = self._parse_field("Beschreibung", String)

    def enrich(self, cache_path: str, rewrite_cache: bool = False):
        raise NotImplementedError

    def serialize_dikusa(self, g: Graph) -> URIRef:
        node = dikusa_export.node_iri(self.id)
        g.add((node, RDF.type, dikusa_export.CORE.published_work))
        dikusa_export.add_label(
            g,
            node,
            getattr(self.title, "value", None),
            fallback=getattr(self.id, "id", None),
        )
        title = getattr(self.title, "value", None)
        if title:
            dikusa_export.add_title(g, node, title)
        description = getattr(self.description, "value", None)
        if description:
            dikusa_export.add_description(g, node, description)
        url = getattr(self.permalink, "url", None)
        if url:
            g.add(
                (
                    node,
                    dikusa_export.CORE.is_same_as_external_reference,
                    Literal(url, datatype=XSD.anyURI),
                )
            )
        return node

    def serialize_json(self, registry=None):
        return {
            "id": getattr(self.id, "id", None),
            "title": getattr(self.title, "value", None),
            "permalink": getattr(self.permalink, "url", None),
            "description": getattr(self.description, "value", None),
        }


class HerrnhutLocation(HerrnhutObject):
    def __init__(self, raw_input: dict):
        # Set by enrich(); stay None if enrichment is skipped or fails.
        self.coordinates: dict | None = None
        self.start: ISO8601_2_Date | None = None
        self.end: ISO8601_2_Date | None = None
        self.founder: str | None = None
        super().__init__(raw_input)

    def _parse_input(self):
        self.id = self._parse_field("ID", LocationID)
        self.name = self._parse_field("Name", String)
        self.variants = self._parse_field(
            "Varianten", LanguageTaggedString, is_list=True
        )
        self.wikidata = self._parse_field(
            "Wikidata",
            partial(URL, pattern=WIKIDATA_URL_PATTERN),
        )
        self.description = self._parse_field("Beschreibung", String)

    def _wikidata_date(self, raw: str | None, field: str) -> ISO8601_2_Date | None:
        """Converts a date string from the Wikidata cache ('YYYY', 'YYYY-MM' or 'YYYY-MM-DD') to a date.

        Cache entries written before precision handling hold full datetimes
        such as '+1722-01-01T00:00:00Z'; these are read as day-level dates.
        """
        match = re.match(r"^\+?(\d{4}(?:-\d{2}){0,2})", raw or "")
        if not match:
            return None
        try:
            return ISO8601_2_Date(match.group(1))
        except ValueError as e:
            warnings.warn(f"Invalid Wikidata {field} date for location {self.id}: {e}")
            return None

    def enrich(self, cache_path: str, rewrite_cache: bool = False):
        """Enrich location with coordinates, temporal range, and founder from Wikidata.
        Adds attributes: coordinates ({lat, lon} or None), start, end, founder.
        """
        wikidata_url = getattr(self.wikidata, "url", None)
        if not wikidata_url:
            return
        try:
            data = fetch_location_data_from_wikidata(
                wikidata_url, cache_path, rewrite_cache=rewrite_cache
            )
        except Exception as e:
            warnings.warn(
                f"Wikidata enrichment failed for location {self.id} ({wikidata_url}): {e}"
            )
            return
        self.coordinates = data["coordinates"]  # {lat, lon} or None
        self.start = self._wikidata_date(data["start"], "start")
        self.end = self._wikidata_date(data["end"], "end")
        self.founder = data["founder"]  # label string or None

    def serialize_dikusa(self, g: Graph) -> URIRef:
        """Adds this location as a :place with names, identifiers, coordinates and existence dates.

        Wikidata-enriched attributes (coordinates, start, end, founder) are only
        written if enrich() found them. The founder has no relation in the
        ontology yet and is kept as a comment.
        """
        node = dikusa_export.node_iri(self.id)
        g.add((node, RDF.type, dikusa_export.CORE.place))
        dikusa_export.add_label(
            g,
            node,
            getattr(self.name, "value", None),
            fallback=getattr(self.id, "id", None),
        )

        name = getattr(self.name, "value", None)
        if name:
            dikusa_export.add_name(g, node, name, True, attested=self.name)
        for variant in self.variants:
            dikusa_export.add_name(
                g, node, variant.value, False, lang=variant.lang or None
            )
        description = getattr(self.description, "value", None)
        if description:
            dikusa_export.add_description(
                g, node, description, attested=self.description
            )
        dikusa_export.add_identifier(
            g, node, dikusa_export.CORE.wikidata, getattr(self.wikidata, "url", None)
        )

        coordinates = self.coordinates
        if coordinates:
            point = dikusa_export.sub_node(node, "coordinates")
            g.add((node, dikusa_export.CORE.has_coordinates, point))
            g.add((point, RDF.type, dikusa_export.CORE.coordinates))
            geojson = json.dumps(
                {
                    "type": "Point",
                    "coordinates": [coordinates["lon"], coordinates["lat"]],
                }
            )
            g.add((point, dikusa_export.CORE.has_coordinates_value, Literal(geojson)))

        dikusa_export.add_existence_change(g, node, True, self.start)
        dikusa_export.add_existence_change(g, node, False, self.end)
        if self.founder:
            dikusa_export.add_comment(g, node, f"Gründer: {self.founder}")
        return node

    def serialize_json(self, registry=None):
        coords = self.coordinates
        geometry = (
            {"type": "Point", "coordinates": [coords["lon"], coords["lat"]]}
            if coords
            else None
        )

        start = self.start
        end = self.end
        if start or end:
            # Use ".." for an open bound
            def _iso(date):
                return date.iso8601_1_string() if date else ".."

            time = {"interval": [_iso(start), _iso(end)]}
        else:
            time = None

        return {
            "type": "Feature",
            "id": getattr(self.id, "id", None),
            "featureType": "HerrnhutLocation",
            "time": time,
            "geometry": geometry,
            "properties": {
                "name": getattr(self.name, "value", None),
                "variants": [{"name": v.value, "lang": v.lang} for v in self.variants],
                "wikidata": getattr(self.wikidata, "url", None),
                "description": getattr(self.description, "value", None),
                "founder": self.founder,
            },
        }


class HerrnhutCollection(HerrnhutObject):
    def _parse_input(self):
        self.id = self._parse_field("ID", CollectionID)
        self.nybg_herbarium_code = self._parse_field("NYBG Herbarcode", String)
        self.name = self._parse_field("Name der Sammlung", String)
        self.part_of_collection = self._parse_field("Teilsammlung von", CollectionID)
        self.holding_institutions = self._parse_field(
            "Sammlungshaltende Institution", String, is_list=True
        )
        self.website = self._parse_field("Webseite", URL)
        self.notes = self._parse_field("Anmerkungen", String)

    def enrich(self, cache_path: str, rewrite_cache: bool = False):
        raise NotImplementedError

    def serialize_dikusa(self, g: Graph) -> URIRef:
        node = dikusa_export.node_iri(self.id)
        g.add((node, RDF.type, dikusa_export.NFPM.collection))
        dikusa_export.add_label(
            g,
            node,
            getattr(self.name, "value", None),
            fallback=getattr(self.id, "id", None),
        )
        name = getattr(self.name, "value", None)
        if name:
            dikusa_export.add_name(g, node, name, True)
        code = getattr(self.nybg_herbarium_code, "value", None)
        if code:
            g.add((node, dikusa_export.NFPM.has_herbarium_code, Literal(code)))
        if getattr(self.part_of_collection, "id", None):
            g.add(
                (
                    node,
                    dikusa_export.NFPM.is_part_of_collection,
                    dikusa_export.node_iri(self.part_of_collection),
                )
            )
        for institution in self.holding_institutions:
            holder = dikusa_export.add_group_node(g, institution.value)
            g.add((node, dikusa_export.NFPM.is_held_by, holder))
        url = getattr(self.website, "url", None)
        if url:
            g.add(
                (
                    node,
                    dikusa_export.NFPM.has_website,
                    Literal(url, datatype=XSD.anyURI),
                )
            )
        dikusa_export.add_comment(g, node, getattr(self.notes, "value", None))
        return node

    def serialize_json(self, registry=None):
        return {
            "id": getattr(self.id, "id", None),
            "nybg_herbarium_code": getattr(self.nybg_herbarium_code, "value", None),
            "name": getattr(self.name, "value", None),
            "part_of_collection": getattr(self.part_of_collection, "id", None),
            "holding_institutions": [
                getattr(h, "value", None) for h in self.holding_institutions
            ],
            "website": getattr(self.website, "url", None),
            "notes": getattr(self.notes, "value", None),
        }
