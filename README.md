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
