> [!NOTE]
> **Translation note** — English translation of `datenmodell_sammlungen.md`, produced with the AI model DeepSeek-V4.1-Flash The German original remains the authoritative version. Identifiers, codes and literal values from the data (e.g. `ja`/`nein`, codelist codes, example strings) are left in German; internal links point to the translated `*_en.md` files.

# Data model – Collections

## Preamble

> Text parts highlighted in this way are comments.

This table describes the columns of the *Sammlungen* spreadsheet, which serves to record collections in which herbarium specimens produced in the course of the Moravian mission are kept.

__In this schema only the fields *ID* and *Name of the collection* are required, all others are optional. However, the following always applies: the more fields are filled in, the better.__

## Data types

[The data types are defined here](./data_types_en.md)

## Fields (columns)

### ID

*ID*, **required**

Unique identifier of the collection. Starts with the prefix `C-` (Collection) followed by a combination of letters. If the collection in question is indexed in NYBG (2nd column), the combination of letters is identical to the NYBG herbarcode (all uppercase). If, however, the collection is not indexed in NYBG and therefore no NYBG herbarcode exists, an arbitrary sequence of lowercase letters that is unique in the table is used instead, e.g. `hzoo` for Herrnhuter Zoologische Sammlung.

- `C-hzoo`
- `C-B`
- `C-DR`
- `C-COI`

### NYBG Herbarcode

*String*

Collection or herbarium code, if available. It serves unambiguous identification in international registers.
The codes are assigned by the New York Botanical Garden (NYBG) and can be looked up in the [Index Herbariorum](https://sweetgum.nybg.org/science/ih/).

- ` `
- `B`
- `DR`
- `COI`

### Collection name

*String*, **required**

Name of the collection or herbarium.

- `Herrnhuter Zoologische Sammlung (aus Barby)`
- `Herbarium Berolinense`
- `Herbarium Dresdense`
- `Herbarium of the University of Coimbra`

### Part of collection

*ID*

ID (from the collections table) of the superordinate collection, if this collection is part of another collection.
- `C-ANSP`

### Place
*String*

Rough indication of the place where the collection is located (place, (state)/country). 
- `Dresden, BRD`

### Holding institution

*List of Strings*

Name(s) of the institution(s) to which the collection belongs. Multiple values are separated by `|`.

- `ZE Botanischer Garten und Botanisches Museum, Freie Universität Berlin`
- `Institut für Botanik, Technische Universität Dresden`
- `Herbarium of the University of Coimbra, Department of Life Sciences`

### Website

*URL*

Official website of the collection or of the institution.

- `http://www.botanicalcollections.be`
- `https://tu-dresden.de/mn/biologie/botanik/herbarium`
- `https://coicatalogue.uc.pt/`

### Notes

*String*

Free text field for additional notes or contextual information.
