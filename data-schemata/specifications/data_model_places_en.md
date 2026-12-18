> [!NOTE]
> **Translation note** — English translation of `datenmodell_orte.md`, produced with the AI model DeepSeek-V4.1-Flash The German original remains the authoritative version. Identifiers, codes and literal values from the data (e.g. `ja`/`nein`, codelist codes, example strings) are left in German; internal links point to the translated `*_en.md` files.

# Data model – Places

## Preamble

The data model for the gazetteer is based on the Linked Places Format in its tabular variant ([LP-TSV v0.5](https://github.com/LinkedPasts/linked-places-format/blob/main/tsv_0.5.md)). **The fields _ID_ and _Name_ as well as either _GeoNames type_ or _AAT type_ are mandatory.**

## Data types

[The data types are defined here](./data_types_en.md)

## Fields (columns)

### ID
*ID*, **required\***

Unique identifier of the place. Starts with the letter `L` (Location) and is followed by seven digits. 
- `L0012000`

### Name
*String*, **required\***

A single _preferred_ place name that serves as the title of the record.

- `Sansibar`

### Variants
*List of Structured Strings*

Name and/or language variants according to the BCP 47 standard:  
`{Name}@Language[-Script][-Region][-Variant]`

Examples:  
- `Zanzibar@sw | Zanzíbar@es-ES | Sansibar@de-DE-1901 | 蒙巴萨@zh-Hans-CN`

### Wikidata
*URL*

URL to the entry for the place in Wikidata.

### Description
*String*

Short descriptive text about the place.
