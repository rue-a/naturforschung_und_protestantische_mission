> [!NOTE]
> **Translation note** — English translation of `datenmodell_manuskripte.md`, produced with the AI model DeepSeek-V4.1-Flash The German original remains the authoritative version. Identifiers, codes and literal values from the data (e.g. `ja`/`nein`, codelist codes, example strings) are left in German; internal links point to the translated `*_en.md` files.

# Data model – Manuscripts

## Preamble


This table describes the columns of the Manuscripts table. In the context of this project, a manuscript denotes a handwritten text.

__In this schema the fields *ID* and *Archiv* and *Signatur* are required, all others are optional. However, the following always applies: the more fields are filled in, the better.__

## Data types

[The data types are defined here](./data_types_en.md)



## Fields (columns)



### ID
*ID*, **required**

Unique identifier. Starts with the letter `M` (Manuscript) and is followed by seven digits.  
- `M0000010`  
- `M0020000`

### Archive
*ID*, **required**

ID (from the archives table) of the archive in which the manuscript is kept. 
- `A0001000`

### Shelfmark
*String*, **required**

Shelfmark/stock reference under which the source can be found in the archive.
- `ThS.A.132.a`
- `Sig. 1944`

### Title
*String*, **required**

Full designation of the source. May contain authors, place of origin and date. The structure of the title is not prescribed, but the following is recommended: 
`<Authors (first names surnames), comma-separated>: <Title>, <Place of origin> (<Date of origin>)`.
- `Johann Jakob Bossart: Tagebuch Botanischer Exkursionen (1766)`
- `Philip Christian Gottlieb Reuter: Hortus Medicus (1761)`

or for letters:
`Letter(s): <Senders (first names surnames), comma-separated> to <Recipients (first names surnames), comma-separated> (<Date>)`
- `Brief: Johann Jakob Bossart an Philip Christian Gottlieb Reuter (1767-04-01)`

Date specifications preferably according to [ISO 8601-2](./data_types_en.md#iso8601-2_date).

### Permalink
*URL*

Stable link to a digitised copy or catalogue entry, if available.

### Description
*String*

Further information on the source. What is its content? Does it show any peculiarities? Are there perhaps transcripts?

### Wikidata ID
*String*

Wikidata ID of the object.
