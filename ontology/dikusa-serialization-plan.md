## Plan: DIKUSA-core serialization with RDFCore

Each `Herrnhut*` object gets `serialize_dikusa(g, registry)`, which adds triples to one shared RDFCore `Graph` and returns the node IRI. `parse_excel.py` calls it for all six dicts and writes `data/dikusa.ttl` with `g.serialize(format="turtle12", rdf_version="1.2")`.

**Phase 1: Foundation**
1. Add `rdfcore` to [pyproject.toml](pyproject.toml). The `uv` environment already installs it, and the temp test imported it.
2. Create `projectlibs/py/helpers/dikusa.py` with:
   - the `Namespace` objects: core (`:`), `nfpm`, and one per entity type (`person`, `place`, `archive`, `manuscript`, `literature`, `collection`). Local names are plain IDs like `P0010000`, with no `/`, so Turtle can compact them.
   - `new_graph()`, which creates the `Graph` and binds only these prefixes plus rdf/rdfs/xsd/owl. First check whether the default ~25 prefixes can be switched off (`Graph(bind_namespaces="none")` or unbinding), and fall back to removing them after creation.
   - `add_name`, `add_id` (an `:id` node with `has_id_value` and `has_id_type`) and `add_external_ref`.
   - `add_date`, which maps `ISO8601_2_Date` and `ISO8601_2_Period` onto earliest/latest or begin/end `xsd:date` pairs, expanding partial and uncertain dates (`~`, `?`, `%`) into ranges.
   - `add_attested(g, s, p, o, source, registry)`. It adds `(s, p, o)`. Then, if `source` is set, it gets or creates the reifier for that triple, adds `rdf:reifies` with a `TripleTerm`, and adds `:has_provenance_URL`, `:has_provenance_resource` or `:has_provenance_text`. The reifier is an IRI derived from a hash of the triple, in a `nfpm:` attestation namespace, so repeated calls reuse one reifier. A reifier type (`:citation` or a small `nfpm:attestation` class) is a decision still to be made, based on the schema.
3. Add an abstract `serialize_dikusa` to `HerrnhutObject` in [herrnhut_objects.py](projectlibs/py/herrnhut_objects.py). Add small RDF conversion helpers for `String`, `URL`, `Variant`, the dates and the `ID`s in [field_datatypes.py](projectlibs/py/field_datatypes.py).

**Phase 2: Entities (parallel, depend on Phase 1)**
4. `HerrnhutLocation` becomes a `:place`. It gets names and variants, coordinates as a GeoJSON string, begin/end of existence, a Wikidata `:id` plus external reference, a description, and the founder as `rdfs:comment`.
5. `HerrnhutPerson` becomes a `:person`:
   - names
   - birth and death as `:life_state_change` nodes with place and dates
   - `places_of_effect` as `:person_place_relation` nodes with dates and `has_occupation`; the institution goes in a comment
   - relatives as `:person_person_relation`
   - `links.*` as `:id` nodes
   - `member_of_moravians` as a `:person_group_relation`
   - botany content as `:event`/`:participant` or `:citation` nodes
   - every sourced statement goes through `add_attested`
6. `HerrnhutManuscript` becomes a `:physical_work`. `HerrnhutLiterature` becomes a `:published_work`.
7. `HerrnhutArchive` becomes `nfpm:archive`, with `nfpm:has_abbreviation` and `nfpm:has_website`.
8. `HerrnhutCollection` becomes `nfpm:collection`, with `nfpm:has_herbarium_code`, `nfpm:is_part_of_collection`, `nfpm:is_held_by`, `nfpm:has_website` and notes as a comment.
9. Cross-references call the target's `serialize_dikusa` after a registry lookup, guarded by a memo set so each IRI is serialized once.

**Phase 3: Driver (depends on Phase 2)**
10. In [parse_excel.py](parse_excel.py), add `DIKUSA_OUTPUT = "data/dikusa.ttl"` next to the other output constants. After the existing serialization, build the graph with `new_graph()`, loop over `persons`, `locations`, `archives`, `manuscripts`, `literature` and `collections`, then serialize and write.

**Verification**
1. Run `uv run parse_excel.py`. It should write `data/dikusa.ttl` without errors.
2. Reparse with `Graph().parse(..., format="turtle12")` and compare triple counts. Parse [dikusa-nfpm-extension.ttl](ontology/dikusa-nfpm-extension.ttl) too.
3. Spot-check P0010000 against `data/persons.json`: birth and death dates, places of effect, and that each sourced statement has one reifier.
4. Compare the number of entities per type against the Excel sheet rows.
5. Optional SHACL check against the core schema with `pyshacl`.

**Accepted limits**
- The writer emits one triple per line without `{| |}`, and `rdf:reifies` triples show the provenance. The output is valid Turtle 1.2 and parses back, but is not pretty.
- Excluded: the JSON outputs, the frontend, and founder-as-relation.

**Still open**
- The reifier class (`:citation` versus `nfpm:attestation`) needs a quick check of `:citation` in the core schema.
- The botany role terms for step 5 need defining in the extension.
- The prefix-suppression option for `Graph` needs a quick test in `temp/rdfcore_test`.
