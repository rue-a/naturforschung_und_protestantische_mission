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


## Diagrams


### Data Flow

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
### Data Type Classes

```mermaid
---
config:
  layout: elk
---
classDiagram
direction TB

class AttestableDatatype {
  <<abstract>>
  raw: str
  source: ReferenceDocument
}

class ReferenceDocument {
  document: URL | LiteratureID | ManuscriptID
}

class WorkID {
  document: LiteratureID | ManuscriptID
}

class URL {
  DEFAULT_URL_PATTERN: str = ...
  url: str
}

class ID {
  <<abstract>>
  PREFIX: str
  PATTERN: str
  id: str
}

class PersonID {
  PREFIX = P
  PATTERN = ...
}
class LiteratureID {
  PREFIX = R
  PATTERN = ...
}
class LocationID {
  PREFIX = L
  PATTERN = ...
}
class ManuscriptID {
  PREFIX = M
  PATTERN = ...
}
class ArchiveID {
  PREFIX = A
  PATTERN = ...
}
class CollectionID {
  PREFIX = C
  PATTERN = ...
}

class String {
  value: str
}

class CodelistValue {
  code: str
  label: str
}

class ISO8601_2_Temporal {
  <<abstract>>
}

class ISO8601_2_Date {
  date: str
}

class ISO8601_2_Period {
  start: ISO8601_2_Date
  end: ISO8601_2_Date
}

class LanguageTaggedString {
  value: str
  lang: str
}

class PlaceOfEffect {
  temporal: ISO8601_2_Temporal
  place: LocationID
  institution: str
  occupation: str
}

%% INHERITANCE
AttestableDatatype <|-- ReferenceDocument
AttestableDatatype <|-- WorkID
AttestableDatatype <|-- URL
AttestableDatatype <|-- ID
AttestableDatatype <|-- String
AttestableDatatype <|-- CodelistValue
AttestableDatatype <|-- ISO8601_2_Temporal
AttestableDatatype <|-- LanguageTaggedString
AttestableDatatype <|-- PlaceOfEffect

ID <|-- PersonID
ID <|-- LiteratureID
ID <|-- LocationID
ID <|-- ManuscriptID
ID <|-- ArchiveID
ID <|-- CollectionID

ISO8601_2_Temporal <|-- ISO8601_2_Date
ISO8601_2_Temporal <|-- ISO8601_2_Period

%% RELATIONSHIPS
AttestableDatatype ..> ReferenceDocument : source
ISO8601_2_Period ..> ISO8601_2_Date : start
ISO8601_2_Period ..> ISO8601_2_Date : end
PlaceOfEffect ..> ISO8601_2_Temporal : temporal
PlaceOfEffect ..> LocationID : place
ReferenceDocument ..> URL : document
ReferenceDocument ..> LiteratureID : document
ReferenceDocument ..> ManuscriptID : document
WorkID ..> LiteratureID : document
WorkID ..> ManuscriptID : document
```

### Research Object Classes


```mermaid
classDiagram
    class HerrnhutObject {
        <<abstract>>
        list~tuple~ \_errors
        dict \_input_data
        \_\_init__(raw_input: dict)
        \_parse_input()
        enrich(cache_path: str, rewrite_cache: boolean)
        serialize_json(registry: Registry)
        serialize_dikusa(g: Graph) URIRef
        \_parse_field(column: str, parser: Callable, is_list: boolean)
        \_parse_singleton_field(column: str, parser: Callable)
        \_parse_list_field(column: str, parser: Callable)
    }

    class HerrnhutPerson {
        PersonID id
        CodelistValue visible
        String name_preferred
        String name_surname
        String name_birth_name
        String name_given_name
        list~String~ name_affixes
        String name_notes
        list~PersonID~ relatives_siblings
        list~PersonID~ relatives_spouses
        list~PersonID~ relatives_children
        String relatives_notes
        URL link_wikidata
        URL link_gnd
        URL link_factgrid
        URL link_bionomia
        URL link_saebi
        list~CodelistValue~ member_of_moravians
        ISO8601_2_Date birth_date
        String birth_date_notes
        LocationID birth_location
        String birth_location_notes
        ISO8601_2_Date death_date
        String death_date_notes
        LocationID death_location
        String death_location_notes
        list~PlaceOfEffect~ places_of_effect
        list~WorkID~ moravian_curriculum_vitae
        list~PersonID~ contact_with_moravians
        list~PersonID~ contact_with_non_moravians
        list~String~ botany_focuses
        list~CollectionID~ botany_contribution_to_collections_object_evidence
        list~CollectionID~ botany_contribution_to_collections_database_evidence
        list~CollectionID~ botany_contribution_to_collections_literature_evidence
        String botany_contribution_to_collections_notes
        list~ManuscriptID~ botany_works_manuscripts
        list~LiteratureID~ botany_works_printed
        list~WorkID~ botany_citations_in_botanical_works_by_others
        list~WorkID~ works_without_botanical_context
        list~WorkID~ citations_in_non_botanical_works_by_others
    }

    class HerrnhutArchive {
        ArchiveID id
        String name
        list~String~ abbreviations
        URL link
    }

    class HerrnhutManuscript {
        ManuscriptID id
        ArchiveID archive
        String signature
        String title
        URL permalink
        String description
        String wikidata_id
    }

    class HerrnhutLiterature {
        LiteratureID id
        String title
        URL permalink
        String description
    }

    class HerrnhutLocation {
        LocationID id
        String name
        list~LanguageTaggedString~ variants
        URL wikidata
        String description
        dict coordinates
        ISO8601_2_Date start
        ISO8601_2_Date end
        str founder
    }

    class HerrnhutCollection {
        CollectionID id
        String nybg_herbarium_code
        String name
        CollectionID part_of_collection
        list~String~ holding_institutions
        URL website
        String notes
    }

    HerrnhutObject <|-- HerrnhutPerson
    HerrnhutObject <|-- HerrnhutArchive
    HerrnhutObject <|-- HerrnhutManuscript
    HerrnhutObject <|-- HerrnhutLiterature
    HerrnhutObject <|-- HerrnhutLocation
    HerrnhutObject <|-- HerrnhutCollection

    HerrnhutPerson ..> HerrnhutPerson : relatives / contacts
    HerrnhutPerson ..> HerrnhutLocation : birth, death, places of effect
    HerrnhutPerson ..> HerrnhutCollection : botany contributions
    HerrnhutPerson ..> HerrnhutManuscript : botany manuscripts
    HerrnhutPerson ..> HerrnhutLiterature : botany printed works
    HerrnhutManuscript ..> HerrnhutArchive : archive
    HerrnhutCollection ..> HerrnhutCollection : part_of_collection
```