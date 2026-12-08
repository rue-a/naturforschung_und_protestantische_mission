# Naturforschung & protestantische Mission

> Dieses Repositorium befindet sich im Aufbau.

## Datenmodell

_[Datentypen](data-schemata/specifications/datentypen.md)_
- [Personen](data-schemata/specifications/datenmodell_personen.md)
- [Literatur](data-schemata/specifications/datenmodell_literatur.md)
- [Manuskripte](data-schemata/specifications/datenmodell_manuskripte.md)
- [Archive](data-schemata/specifications/datenmodell_archive.md)
- [Sammlungen](data-schemata/specifications/datenmodell_sammlungen.md)
- [Orte](data-schemata/specifications/datenmodell_orte.md)

```mermaid
---
config:
  layout: elk
---
flowchart TD
    subgraph INPUTS [" "]
        direction LR
        SPEC[/"Specifications<br/>(Markdown)"/]
        XLSX("<b>Data Collection<br/>(XLSX)</b>")
        CACHE("(Cached)<br/>Wikidata")
        ONT("DIKUSA Core Ontology<br/>and Extension (RDF 1.2)")
    end

    P["Validation &amp; Transformation<br/>(Python)"]

    CACHE -->|"is queried by /<br>is updated by"| P
    XLSX ==>|"is ingested by"| P
    SPEC -. "informs" .-> P
    ONT -. "informs" .-> P

    subgraph OUTPUTS [" "]
        direction LR
        WEB("Website Data<br/>(JSON)")
        TTL("<b>Semantic Data<br/>(RDF 1.2)</b>")
        ERR[/"Validation Errors<br/>(Markdown)"/]
    end

    P ==>|"serializes"| WEB
    P ==>|"serializes"| TTL
    P -->|"logs"| ERR

    ONT -. "validates" .-> TTL

    SITE(["<b>Static Website</b>"])
    WEB ==>|"is queried by"| SITE
    ERR -. "informs" .-> XLSX

    linkStyle default stroke:#424242,fill:none

    style INPUTS fill:none,stroke:none
    style OUTPUTS fill:none,stroke:none

    classDef input fill:#e8f5e9,stroke:#2e7d32,color:#1b5e20
    classDef cache fill:#f5f5f5,stroke:#2e7d32,color:#1b5e20
    classDef process fill:#fff3e0,stroke:#ef6c00,color:#e65100,stroke-width:2px
    classDef output fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef web_json fill:#f5f5f5,stroke:#1565c0,color:#0d47a1
    classDef spec fill:#fffde7,stroke:#f9a825,color:#5d4037
    classDef deliverable stroke-width:2.5px
    classDef report fill:#ffebee,stroke:#c62828,color:#b71c1c

    class XLSX input
    class CACHE cache
    class P process
    class TTL,SITE output
    class WEB web_json
    class SPEC,ONT spec
    class TTL,SITE deliverable
    class ERR report
```


```mermaid
---
config:
  layout: elk
---
classDiagram
    direction TD


    class AttestableDatatype {
        <<abstract>>
        +raw: str
        +source: ReferenceDocument
        #_parse_value(value)*
        #_split_value_and_source()
        +__str__()
    }
    class ReferenceDocument {
        +document: URL | LiteratureID | ManuscriptID
    }
    class WorkID {
        +document
    }
    class URL {
        +url: str
    }
    class String {
        +value: str
    }
    class EncodedString {
        +encoded_value
        +decoded_value
    }
    class Variant {
        +variant: str
        +lang_tag: str
    }
    class PlaceOfEffect {
        +temporal: ISO8601_2_Temporal
        +place: LocationID
        +institution: str
        +occupation: str
    }
    class ID {
        <<abstract>>
        +PREFIX
        +PATTERN
        +id: str
    }
    class PersonID
    class LocationID
    class ArchiveID
    class ManuscriptID
    class LiteratureID
    class CollectionID
    class ISO8601_2_Temporal {
        <<abstract>>
        +formatted()*
        +iso8601_2_string()*
    }
    class ISO8601_2_Date
    class ISO8601_2_Period

    AttestableDatatype <|-- ReferenceDocument
    AttestableDatatype <|-- WorkID
    AttestableDatatype <|-- URL
    AttestableDatatype <|-- String
    AttestableDatatype <|-- EncodedString
    AttestableDatatype <|-- Variant
    AttestableDatatype <|-- PlaceOfEffect
    AttestableDatatype <|-- ID
    AttestableDatatype <|-- ISO8601_2_Temporal
    ID <|-- PersonID
    ID <|-- LocationID
    ID <|-- ArchiveID
    ID <|-- ManuscriptID
    ID <|-- LiteratureID
    ID <|-- CollectionID
    ISO8601_2_Temporal <|-- ISO8601_2_Date
    ISO8601_2_Temporal <|-- ISO8601_2_Period
    AttestableDatatype --> "0..1" ReferenceDocument : source
    PlaceOfEffect --> ISO8601_2_Temporal
    PlaceOfEffect --> LocationID

    %% ───────── Domain objects ─────────
    class HerrnhutObject {
        <<abstract>>
        -_errors: list
        #_parse_input(raw)*
        +enrich(cache_path, rewrite_cache)*
        +to_dict(registry)*
        +serialize_dikusa(g)*
        #_parse_field()
        #_parse_list_field()
    }
    class HerrnhutPerson {
        +id: PersonID
        +name, relatives, links
        +birth, death
        +places_of_effect
        +botany, contact, works, citations
        +life_trajectory
        -_create_life_trajectory(locations)
    }
    class HerrnhutLocation {
        +id: LocationID
        +name, variants, wikidata
        +coordinates, start, end, founder
    }
    class HerrnhutArchive {
        +id: ArchiveID
    }
    class HerrnhutManuscript {
        +id: ManuscriptID
    }
    class HerrnhutLiterature {
        +id: LiteratureID
    }
    class HerrnhutCollection {
        +id: CollectionID
    }
    HerrnhutObject <|-- HerrnhutPerson
    HerrnhutObject <|-- HerrnhutLocation
    HerrnhutObject <|-- HerrnhutArchive
    HerrnhutObject <|-- HerrnhutManuscript
    HerrnhutObject <|-- HerrnhutLiterature
    HerrnhutObject <|-- HerrnhutCollection
    HerrnhutObject ..> AttestableDatatype : parses fields into

    HerrnhutPerson "1" *-- "0..1" LifeTrajectory
    HerrnhutPerson ..> LocationID : birth / death / POE
    HerrnhutManuscript ..> ArchiveID
    HerrnhutCollection ..> CollectionID : part_of_collection

    %% ───────── Helpers ─────────
    class LifeTrajectory {
        +features: list
        -_build(person)
        +to_dict()
    }
    class LifeTrajectoryFeature {
        +feature_type
        +time
        +geometry
        +properties
        +to_dict()
    }
    LifeTrajectory "1" *-- "*" LifeTrajectoryFeature
    LifeTrajectory ..> HerrnhutLocation : looks up

    class Registry {
        +resolve_person(id)
        +resolve_location(id)
        +resolve_archive(id)
        +resolve_manuscript(id)
        +resolve_literature(id)
        +resolve_collection(id)
        +resolve_work(id)
        +resolve_*_attested(x)
    }
    Registry o-- HerrnhutPerson
    Registry o-- HerrnhutLocation
    Registry o-- HerrnhutArchive
    Registry o-- HerrnhutManuscript
    Registry o-- HerrnhutLiterature
    Registry o-- HerrnhutCollection

    %% ───────── Output modules (functions only) ─────────
    class website_export {
        <<module>>
        +source_dict()
        +labelled()
        +date()
        +encoded()
        +create_feature_collection()
    }
    class dikusa_export {
        <<module>>
        +new_dikusa_graph()
        +node_iri()
        +add_name()
        +add_statement()
        +add_timepoint()
        +add_timeframe()
        +add_identifier()
        +...
    }
    class wikidata_utils {
        <<module>>
        +fetch_person_data_from_wikipedia()
        +fetch_location_data_from_wikidata()
    }

    HerrnhutObject ..> website_export : to_dict
    HerrnhutObject ..> dikusa_export : serialize_dikusa
    HerrnhutPerson ..> wikidata_utils : enrich
    HerrnhutLocation ..> wikidata_utils : enrich
    website_export ..> Registry : duck-typed
    Registry ..> website_export : source_dict
```



```mermaid
---
config:
  layout: elk
---
classDiagram
    direction TB

    class AttestableDatatype {
        <<abstract>>
        +raw: str
        +source: ReferenceDocument
        #_parse_value(value)*
        #_split_value_and_source()
        +__str__()
    }

    class ReferenceDocument {
        +document: URL | LiteratureID | ManuscriptID
    }
    class WorkID {
        +document
    }
    class URL {
        +url: str
    }
    class String {
        +value: str
    }
    class EncodedString {
        +encoded_value
        +decoded_value
    }
    class Variant {
        +variant: str
        +lang_tag: str
    }
    class PlaceOfEffect {
        +temporal: ISO8601_2_Temporal
        +place: LocationID
        +institution: str
        +occupation: str
    }

    class ID {
        <<abstract>>
        +PREFIX
        +PATTERN
        +id: str
    }
    class PersonID
    class LocationID
    class ArchiveID
    class ManuscriptID
    class LiteratureID
    class CollectionID

    class ISO8601_2_Temporal {
        <<abstract>>
        +formatted()*
        +iso8601_2_string()*
    }
    class ISO8601_2_Date
    class ISO8601_2_Period

    AttestableDatatype <|-- ReferenceDocument
    AttestableDatatype <|-- WorkID
    AttestableDatatype <|-- URL
    AttestableDatatype <|-- String
    AttestableDatatype <|-- EncodedString
    AttestableDatatype <|-- Variant
    AttestableDatatype <|-- PlaceOfEffect
    AttestableDatatype <|-- ID
    AttestableDatatype <|-- ISO8601_2_Temporal

    ID <|-- PersonID
    ID <|-- LocationID
    ID <|-- ArchiveID
    ID <|-- ManuscriptID
    ID <|-- LiteratureID
    ID <|-- CollectionID

    ISO8601_2_Temporal <|-- ISO8601_2_Date
    ISO8601_2_Temporal <|-- ISO8601_2_Period

    AttestableDatatype --> "0..1" ReferenceDocument : source
    ReferenceDocument ..> URL
    ReferenceDocument ..> LiteratureID
    ReferenceDocument ..> ManuscriptID
    PlaceOfEffect --> ISO8601_2_Temporal : temporal
    PlaceOfEffect --> LocationID : place
```


```mermaid

classDiagram
    direction TB

    class HerrnhutObject {
        <<abstract>>
        -_errors: list
        #_parse_input(raw)*
        +enrich(cache_path, rewrite_cache)*
        +to_dict(registry)*
        +serialize_dikusa(g)*
        #_parse_field(column, raw, constructor)
        #_parse_list_field(column, raw, constructor)
    }

    class HerrnhutPerson {
        +id: PersonID
        +visible: EncodedString
        +name
        +relatives
        +links
        +birth
        +death
        +places_of_effect
        +botany
        +contact
        +works
        +citations
        +life_trajectory: LifeTrajectory
        -_create_life_trajectory(locations)
        -_other_person_id(raw)
    }
    class HerrnhutLocation {
        +id: LocationID
        +name
        +variants
        +wikidata
        +description
        +coordinates
        +start
        +end
        +founder
    }
    class HerrnhutArchive {
        +id: ArchiveID
        +name
        +abbreviations
        +link
    }
    class HerrnhutManuscript {
        +id: ManuscriptID
        +archive: ArchiveID
        +signature
        +title
        +permalink
        +description
        +wikidata_id
    }
    class HerrnhutLiterature {
        +id: LiteratureID
        +title
        +permalink
        +description
    }
    class HerrnhutCollection {
        +id: CollectionID
        +name
        +nybg_herbarium_code
        +part_of_collection: CollectionID
        +holding_institutions
        +website
        +notes
    }

    HerrnhutObject <|-- HerrnhutPerson
    HerrnhutObject <|-- HerrnhutLocation
    HerrnhutObject <|-- HerrnhutArchive
    HerrnhutObject <|-- HerrnhutManuscript
    HerrnhutObject <|-- HerrnhutLiterature
    HerrnhutObject <|-- HerrnhutCollection

    class LifeTrajectory {
        +features: list~LifeTrajectoryFeature~
        -_locs: dict
        -_resolve(location_id)
        -_build(person)
        +to_dict()
    }
    class LifeTrajectoryFeature {
        +feature_type
        +time
        +geometry
        +properties
        +to_dict()
    }

    class Registry {
        +resolve_person(id)
        +resolve_location(id)
        +resolve_archive(id)
        +resolve_manuscript(id)
        +resolve_literature(id)
        +resolve_collection(id)
        +resolve_work(id)
        +resolve_person_attested(p)
        +resolve_location_attested(loc)
        +resolve_collection_attested(c)
        +resolve_manuscript_attested(m)
        +resolve_literature_attested(r)
        +resolve_work_attested(w)
    }

    HerrnhutPerson "1" *-- "0..1" LifeTrajectory
    LifeTrajectory "1" *-- "*" LifeTrajectoryFeature
    LifeTrajectory ..> HerrnhutPerson : builds from
    LifeTrajectory ..> HerrnhutLocation : looks up

    Registry o-- "*" HerrnhutPerson
    Registry o-- "*" HerrnhutLocation
    Registry o-- "*" HerrnhutArchive
    Registry o-- "*" HerrnhutManuscript
    Registry o-- "*" HerrnhutLiterature
    Registry o-- "*" HerrnhutCollection

    HerrnhutObject ..> Registry : to_dict(registry)
    HerrnhutManuscript --> HerrnhutArchive : archive
    HerrnhutCollection --> HerrnhutCollection : part_of_collection
    HerrnhutPerson --> HerrnhutLocation : birth / death / places of effect
```    