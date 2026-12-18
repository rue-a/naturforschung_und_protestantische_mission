> *This README is based on the manuscript of a paper, describing the project's data management.*

# The Moravian Botanists Dataset

Data, specifications, transformation software and website of the research project _Naturwissenschaft und protestantische Mission_ (NPFM), which investigates the influence of the Moravian Church on botanical knowledge production in the 18th and 19th century. The project collects data on the level of individual persons: around 300 missionaries and botanists, their relations, places of activity, plant collections, manuscripts, archival sources and literature.
The repository holds:
| Directory / file | Content |
| --- | --- |
| `data-schemata/specifications/` | The written data collection specifications that govern both the workbook layout and the software |
| `data-schemata/ontology/` | The target schemata: DIKUSA Core Ontology, a project extension, EDTFO |
| `parse_excel.py`, `projectlibs/` | The Python transformation pipeline |
| `data/` | The Excel workbook used for data collection, and the generated outputs (`data/output/`) |
| `website/`, `index.html` | The static website for exploring the data |

## Data Collection Conventions

The Excel workbook is the working interface for the data collectors. Its structure is fixed by the specifications in `data-schemata/specifications/`:
| Convention | Rule |
| --- | --- |
| Persons table | Every person row carries a unique ID of `P` plus seven digits: `P0010000` (Johann Baptist von Albertini), `P0020000` (Carl Gottfried Albrecht), … `P1780000` (Heinrich August Zwick). Persons added later are inserted by fractional indexing so alphabetical order is kept. |
| Other tables | Other entity types have their own tables and ID prefixes: collections `C`, manuscripts `M`, literature `R`, archives `A`, locations `L`. References between entities use IDs, not free text. |
| Multi-valued fields | The pipe symbol `\|` is the universal separator. |
| Nested fields | Semantically connected, single-valued information uses hierarchical column names (`Geburt - Datum`, `Geburt - Ort`); multi-valued information of that kind uses a composite field with a defined internal structure. |
| Dates and periods | Encoded per ISO 8601-1 and ISO 8601-2 (uncertainty, approximation, unspecified components). |
| Assertions | A value may be followed by a source in curly braces: an `M`-ID, an `R`-ID, or an external reference. |
| External references | Reference string formats are defined per field in the specifications. |
| Annotations | Text in square brackets is a note or placeholder for the data collectors and is ignored during parsing. |
| Conflicting data | Where sources disagree, the researchers decide which interpretation the dataset adopts; the adopted value is what enters the data. |

## Pipeline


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

1.  **Parse and validate.** The workbook is read field by field. Each column is parsed     against its declared data type; violations are collected in an error report so the data     collectors can correct them and re-run.
   2.  **Enrich.** Data are completed with information fetched from Wikidata. Results are kept     in a local cache to avoid repeated queries.
   3.  **Export.** The objects are serialised twice: as semantic data for publication, and as     purpose-specific JSON that drives the website.
   
## Software

```
.
├── parse_excel.py                     (Controller)
└── projectlibs
    └── py
        ├── field_datatypes.py         (Model)
        ├── herrnhut_objects.py        (Model)
        └── helpers
            ├── dikusa_export.py
            ├── website_export.py
            └── wikidata_utils.py
```

The model is implemented in two layers. The first layer (`field_datatypes.py`) defines the parsing and validation rules for each data type. All data type classes inherit from `AttestableDatatype`, which separates a value from its source and gives every value an attestation; the base class is also the interface subclasses fulfil with their own parsing and validation methods. The second layer (`herrnhut_objects.py`) defines the research objects: persons, locations, archives, plant collections, manuscripts and literary works. All research object classes inherit from `HerrnhutObject`, an abstract base class defining the common interface for parsing, enriching and serialising.

A research object's constructor maps column names to data types by column-wise calls to a generic parsing method, `_parse_field(column, callable, is_list=False)`. The callable is one of the data type classes, passed directly or partially initialised with `functools.partial` to add column-specific requirements: a mandatory attestation, a codelist, or a URL pattern for external references. The method returns the parsed data type object (or list of objects); failures go into the error report.

In addition to parsing, the research object classes carry methods for enrichment via external queries and for serialisation to RDF and JSON. `parse_excel.py` orchestrates the run.

See also class diagrams at ther end of this file.

## Outputs

### Semantic Data

```
.
├── data
│   └── output
│       └── nfpm.ttl
└── data-schemata
    └── ontology
        ├── dikusa-core-ontology
        │   ├── core_ontology_schema.ttl
        ├── dikusa-nfpm-extension.ttl
        └── edtfo.ttl
```

`nfpm.ttl` maps the data to the classes and properties of the DIKUSA Core Ontology: entities appear as typed resources (persons, places, groups, works, events) linked through object properties; descriptive information hangs on intermediate nodes rather than being attached to the entity as bare literals; temporal information is expressed as date statements with earliest and latest bounds. Provenance is attached at the statement level using RDF 1.2 triple-term reification: a factual triple is wrapped as a triple term and linked to an attestation node carrying the source metadata. `dikusa-nfpm-extension.ttl` adds project-specific classes and properties as subclasses and subproperties of the core concepts; `edtfo.ttl` carries the original ISO 8601-2 date strings alongside the DIKUSA-based temporal statements. Every research object is given a human-readable `rdfs:label`.

### Website

`index.html` plus the files in `website/` form a static site that reads the generated JSON. It offers two linked perspectives:

*   **Personenregister**: a searchable register of persons. A profile shows biographical     information, places of activity, relations and contacts, associated works, citations and     contributions to plant collections, with a map of the person's life trajectory where     geographic data exist.
   *   **Orte**: an interactive map. Selecting a location opens a sidebar with descriptive     information and links to associated persons and events (births, deaths, prolonged stays).
   
Both views link to each other; the current selection is written to the URL by identifier, so views can be bookmarked. Attested statements are highlighted in red and open a popup with the bibliographic and citation metadata on click. Authority and research resources (Wikidata, GND, FactGrid, Bionomia, SäBI) and other external resources are linked from the profiles and open in a new tab.

## Usage

```bash
git clone https://github.com/rue-a/naturforschung_und_protestantische_mission.git
cd naturforschung_und_protestantische_mission
uv sync          # install the Python dependencies with uv (https://docs.astral.sh/uv/)
uv run parse_excel.py
```

The run writes the error report, `data/output/nfpm.ttl` and the JSON files consumed by the site. Requires Python and, for the enrichment step, network access to Wikidata.
The website is static and needs no server: open `index.html` locally, or use the GitHub Pages deployment. 

## Extending

*   **Other specifications.** The software is organised so that `field_datatypes.py` and the     `_parse_field()` calls in `herrnhut_objects.py` can be replaced when the specifications     change, leaving the enrichment and export helpers untouched.
   *   **Other target schemata.** Adding a serialiser to the research object classes, for     CIDOC CRM or a Wikibase instance for example, extends the output without changing the     parsing layer.
   *   **Documentation.** Data modelling decisions and their history are recorded in the     repository's GitHub issues; the resulting rules are in `specifications/`.

LLMs were used in this project to implement and refactor the transformation software, to write the website's source code and to polish the accompanying paper. They were not used to draft the specifications, to change the workbook, or to select the target schema.

## Availability and Citation

This repository is regulary archived at Zenodo: [https://doi.org/10.5281/zenodo.24101052](https://doi.org/10.5281/zenodo.24101052). The archived record links to this repository.
Author: Arne Rümmler (ORCID [0000-0001-8637-9071](https://orcid.org/0000-0001-8637-9071)).

## License

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (Creative Commons Attribution 4.0 International).




## Class Diagrams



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