> [!NOTE]
> **Translation note** — English translation of `datenmodell_personen.md`, produced with the AI model DeepSeek-V4.1-Flash The German original remains the authoritative version. Identifiers, codes and literal values from the data (e.g. `ja`/`nein`, codelist codes, example strings, form templates) are left in German; internal links point to the translated `*_en.md` files.

# Data model – Persons

## Preamble

> Text parts highlighted in this way are comments.

This table described here has two functions: 1) a working tool for collecting overarching information on relevant persons and 2) a source for generating a website that makes relevant parts of the collected information accessible to a broad public. All information serving the second purpose must be recorded in a structured way. This document describes all columns that serve this second purpose.

Unless stated otherwise, the _**Open World Assumption**_ applies to every field, i.e. the absence of information does _not_ mean that there is no information (1), **and** the presence of information does not mean that the information is complete (2). E.g.: (1) If no information is entered in the field _Relatives - Spouses_, this does not mean that the person was not married. Or: If the field _Birth - Place - Birth places_ is empty, this does not mean that there is no place of birth. (2) If a list with three values is entered in the field _Relatives - Children_, this does not mean that the person had only three children, but that they had at least these three children.

__In this schema only the fields _ID_ and _Name - Preferred name_ are required, all others are optional. However, the following always applies: the more fields are filled in, the better.__

## Data types

[The data types are defined here](./data_types_en.md)

## Fields (columns)


### ID 
*ID*, **required**

Unique identifier of the person. Starts with the letter `P` (Person) and is followed by seven digits. 
- `P0012000`

### Inclusion in the persons lexicon
*Boolean*, **required**

Indicates whether the person appears as a separate entry in the online persons lexicon, i.e. was involved in the production of botanical knowledge (then `ja`), or whether the person only has a network-mapping role in the context of this project (then `nein`).
- `ja`
- `nein`

### Name - Preferred name
*String*, **required**

Serves for display, e.g. on the website.
- `Johann Baptist von Albertini`.
- `Alexander Becker` 
- `Carl Gustav von Brinkmann`
- `Dr. August Herrmann Francke`
- `Constantin Theodor Glitsch`

### Name - Surname(s)
*String*

Surname(s) of the person without name affixes. Different spellings of a name are to be indicated by `/` (without surrounding spaces), with the most relevant spelling placed first. Abbreviations are permitted (also as the most relevant spelling).
- `Albertini`
- `Becker`
- `Brinkmann/Brinckmann`
- `Francke`
- `Glitsch`

### Name - Maiden name(s)
*String*

Only to be filled in for female persons. Maiden name(s) of the person incl. noble/name affix. Different spellings of a name are to be indicated by `/` (without surrounding spaces), with the most relevant spelling placed first. Abbreviations are permitted (also as the most relevant spelling).

### Name - Given name(s)
*String*

Given name(s) of the person. Different spellings of a name are to be separated by `/` (without surrounding spaces), with the most relevant spelling placed first. Abbreviations are permitted.
- `Johann Baptist`
- `Alexander`
- `Carl Gustav`
- `August Herrmann`
- `Constantin/Konstantin Theodor`

### Name - Name affix
*List of String*

Any name affixes of the persons. Including but not limited to the following possible values: `auf der`, `Baron von`, `Baronin von`, `D'`, `da`, `Da`, `de`, `De`, `de la`, `del`, `Del`, `di`, `Di`, `dos`, `Edle von`, `Edler von`, `El`, `Freifrau`, `Freifrau von`, `Freiherr`, `Freiherr von`, `Graf`, `Graf von`, `Gräfin`, `Gräfin von`, `jun.`, `La`, `Le`, `Lo`, `Mc`, `O'`, `Prinz von`, `Prinzessin von`, `sen.`, `van`, `van den`, `van der`, `vom`, `von`, `von der`, `zur`, `Al`.

### Name - Notes
*String*

Free text field for notes relating to the name, e.g. further information on alternative spellings or the expansion of abbreviations.

### Relatives - Siblings
*List of IDs*

Unordered list of the siblings of the person relevant (for the project). Siblings are given by means of a person ID, i.e. the siblings must be recorded in this table.

### Relatives - Spouses
*List of IDs*

Ordered list of the person's spouses according to the chronological sequence of the marriages. Spouses are given by means of a person ID, i.e. the spouses must be recorded in this table.

### Relatives - Children
*List of IDs*

Unordered list of the children of the person relevant (for the project). Children are given by means of a person ID, i.e. the children must be recorded in this table.

### Relatives - Notes
*String*

Free text field for notes relating to the relatives, e.g. reasons for several spouses.

### Affiliation with the Moravian Church (Herrnhuter Brüdergemeine)
*List of Strings from Codelist*

| Code        | Description                                                                                                   |
| ----------- | -------------------------------------------------------------------------------------------------------------- |
| `ja-a`      | by birth and upbringing, born and raised in a Moravian community or by Moravian parents |
| `ja-b`      | admitted as an adult, e.g. converts or missionised persons                                                |
| `ja-c`      | taking on church offices within the Moravian Church                                                   |
| `ja-d`      | taking on offices in the educational system of the Moravian Church                                                      |
| `nein-a`    | left (resigned)                                                                                                    |
| `nein-b`    | but important in the network                                                                                       |
| `nein-c`    | to rule out confusion                                                                                 |
| `unbekannt` | affiliation cannot be ruled out.                                                                |
- `ja-a`
- `nein-a | nein-b`

### Links - Wikidata
*URL*

Link to the person's entry in Wikidata. The URL always begins with `https://www.wikidata.org/wiki/`. If nothing is entered, this means that there is no Wikidata entry.

### Links - GND
*URL*

Link to the person's entry in the GND. The URL always begins with `https://d-nb.info/gnd/`. If nothing is entered, this means that there is no GND entry.

### Links - FactGrid
*URL*

Link to the person's entry in FactGrid. The URL always begins with `https://database.factgrid.de/wiki/`. If nothing is entered, this means that there is no FactGrid entry.

### Links - Bionomia
*URL*

Link to the person's entry in Bionomia. The URL always begins with `https://bionomia.net/`. If nothing is entered, this means that there is no Bionomia entry. (Specimen data are mirrored from JACQ to GBIF and retrieved from there by Bionomia; biographical data are retrieved from Wikidata)

### Links - Säbi
*URL*

Link to the person's entry in Säbi. The URL always begins with `https://saebi.isgv.de/person/`. If nothing is entered, this means that there is no Säbi entry.

### Moravian memoirs (Herrnhuter Lebensläufe)
*List of IDs: \<M-ID/R-ID\>*

For every Moravian (at least) one memoir (Lebenslauf) was produced. These memoirs exist as handwritten manuscripts or printed works, i.e. either a manuscript ID (beginning with `M`) or a literature ID (beginning with `R`) is to be entered.

- `M0004100`
- `R0004000`
- `R0004000 | M0004100`

### Birth - Date
*Structured String: \<ISO8601-2_Date\> {\<Reference\>}*

Date of birth of the person with source reference (_Reference_) in curly brackets. Sources may be IDs from other tables or URLs. If there are several contradictory dates of birth, the most plausible one is to be entered. Contradictory assumptions are to be noted in detail in the assumptions.

### Birth - Date - Notes
*String*

### Birth - Place
*Structured String: \<L-ID\> {\<Reference\>}*

Place of birth of the person with source reference (_Reference_) in curly brackets. Places are identified by ID in the places table (L-ID). Sources may be IDs from other tables or URLs. If there are several contradictory places of birth, the most plausible one is to be entered. Contradictory assumptions are to be noted in detail in the assumptions.

### Birth - Place - Notes
*String*

### Death - Date
*Structured String: \<ISO8601-2_Date\> {\<Reference\>}*

Date of death of the person with source reference (_Reference_) in curly brackets. Sources may be IDs from other tables or URLs. If there are several contradictory dates of death, the most plausible one is to be entered. Contradictory assumptions are to be noted in detail in the assumptions.

### Death - Date - Notes
*String*

### Death - Place
*Structured String: \<L-ID\> {\<Reference\>}*

Place of death of the person with source reference (_Reference_) in curly brackets. Places are identified by ID in the places table (L-ID). Sources may be IDs from other tables or URLs.  If there are several contradictory places of death, the most plausible one is to be entered. Contradictory assumptions are to be noted in detail in the assumptions.

### Death - Place - Notes
*String*

### Places of activity
*List of Structured Strings: \<ISO8601_2_Temporal\>; \<L-ID\>; \<String (institution)\>; \<String (function)\> {\<Reference\>}*

List of the person's places of activity. A place of activity consists of: date/period at the place ([ISO8601-2 Temporal](./data_types_en.md#iso8601-2_temporal)), the place itself (L-ID), the institution at which the person worked, their function, and the source from which this information comes. The values date specification, place, institution and function are separated by semicolons; the source follows in curly brackets. **If any of the partial pieces of information is not available, a semicolon must nevertheless be set!**


**Individual examples:**
- `1773/1782; Lxxxxxxx; Knabenanstalt; Schüler {Rxxxxxxx}` (complete)
- `1782/1785; Lxxxxxxx [Niesky]; Pädagogium; Schüler {Rxxxxxxx}` (hint added in square brackets as to which place is hidden behind the L-ID -> see tip below)
- `1785/1788; Lxxxxxxx; ;Schüler {Rxxxxxxx}` (institution unknown)
- `1789/; Lxxxxxxx; Pädagogium; {Rxxxxxxx}` (open period from 1789, function unknown)
- `1796/1808; Lxxxxxxx; Seminar; Dozent, Inspektor, Prediger {Rxxxxxxx}` (several functions can, e.g., be separated by commas)

**Example list:**
```
1773/1782; Lxxxxxxx [Neuwied]; Knabenanstalt; Schüler {Rxxxxxxx} |
1782/1785; Lxxxxxxx [Niesky]; Pädagogium; Schüler {Rxxxxxxx} |
1785/1788; Lxxxxxxx [Barby]; ;Schüler {Rxxxxxxx} |
1789/; Lxxxxxxx [Barby]; Pädagogium; {Rxxxxxxx} |
1796/1808; Lxxxxxxx [Niesky]; Seminar; Dozent, Inspektor, Prediger {Rxxxxxxx}
```

> [!TIP]
>
> Additional information can therefore be written in square brackets, and line breaks can be used for better readability. When the table is read out, all line breaks within fields are removed, and all information in square brackets as well as the square brackets themselves are treated in the same way.
> ```
> 1773/1782; Lxxxxxxx [Neuwied]; Knabenanstalt; Schüler {Rxxxxxxx} |
> 1782/1785; Lxxxxxxx [Niesky]; Pädagogium; Schüler {Rxxxxxxx}
> ```
> 
> becomes
> 
> `1773/1782; Lxxxxxxx; Knabenanstalt; Schüler {Rxxxxxxx} | 1782/1785; Lxxxxxxx; Pädagogium; Schüler {Rxxxxxxx}`

<!-- ### Activities
*List of Structured Strings: \<String\> {\<Reference\>}*

Unordered list of activities that the person carried out in the course of their life. This field serves as a general overview; more detailed information on the context of the activities (where, when, why, etc.) is given in the person's memoir. For each activity, the source should be given in curly brackets. The sources correspond to the data type _References_, i.e. IDs from the literature table (beginning with `R`, IDs from the manuscripts table (beginning with `M`) or permanent URLs.

- `Theologe {R0000015} | Erzieher {M0000250} | Lehrer {M0000250} | Seminardirektor {https://www.bsp-permalink.org/}` -->

### Contact - With Moravians (Herrnhuters)
*List of Structured Strings: \<P-ID\> {\<Reference\>}*

Unordered list of person IDs within the Moravian Church with whom this person demonstrably had contact. For each contact a source must be given in curly brackets. The sources correspond to the data type *References*, i.e. IDs from the literature table (beginning with `R`), IDs from the manuscripts table (beginning with `M`) or permanent URLs.

- `P0000123 {R0000456} | P0000789; 1806-04 {M0000102} |  P0000789; 1806/1809 {M0000102}`


### Contact - With non-Moravians
*List of Structured Strings: \<P-ID\> {\<Reference\>}*

Unordered list of person IDs outside the Moravian Church with whom this person demonstrably had contact. For each contact a source must be given in curly brackets. The sources correspond to the data type *References*, i.e. IDs from the literature table (beginning with `R`), IDs from the manuscripts table (beginning with `M`) or permanent URLs.

- `P0000234 {https://www.example.org/permalink}`
- see also `Contact - With Moravians`

### Biogram
*String*

Written-out short biography of the person. Internal references (person/place/archive/literature/manuscript/collection IDs) are possible and are given in __angle brackets__ and resolved at runtime. Example: `<P0010000> wurde in <L2200000> geboren.` is displayed on the website as: _`Johann Baptist von Albertini wurde in Neuwied geboren.`_

### Botany - Foci
*List of Strings*

Unordered list of topics with a botanical connection to which the person devoted themselves to a particular degree.

### Botany - Contribution to collections (object evidence)
*List of Structured Strings: \<C-ID\> {\<URL\>}*

Persistent link to a concrete object that was collected by the person and is part of the referenced collection. Every referenced collection must be evidenced by exactly one object. Entries follow this pattern: `<ID from the collections table> {<persistent link to the object>}`.

- `C-DR {https://dr.jacq.org/DR086086}`: The object collected by Albertini, to be found at https://dr.jacq.org/DR086086, evidences that Albertini contributed to the collection C-DR (DR, Herbarium Dresdense).

### Botany - Contribution to collections (database evidence)
*List of Structured Strings: \<C-ID\> {\<URL\>}*

Persistent link to a person entry in a database in which it is noted which collections the person contributed to. Entries follow this pattern: `<ID from the collections table> {<persistent link to the database page>}`.

- `C-B {https://www.tropicos.org/person/791} | C-M {https://www.tropicos.org/person/791}`: At https://www.tropicos.org/person/791 it is noted (under _Speciality_) that Albertini contributed to the collections C-B (B, Herbarium Berolinense) and C-M (M, Herbarium der Staatlichen Naturwissenschaftlichen Sammlungen Bayerns).

### Botany - Contribution to collections (literature evidence)
*List of Structured Strings: \<C-ID\> {\<R-ID\>}*

Reference to a literature source in which it is explicitly mentioned that the person contributed to a collection. Entries follow this pattern: `<ID from the collections table> {<ID from the literature table>}`.

### Botany - Contribution to collections - Notes
*String*

Free text field for notes on the evidence, e.g. several possible object evidences, uncertainties in the attribution, or explanations in the case of contradictory sources.

### Botany - Manuscripts by the person
*List of IDs*

Unordered list of IDs of manuscripts with a botanical connection from the manuscripts table whose author is the person.

### Botany - Printed works by the person
*List of IDs*

Unordered list of IDs of printed works with a botanical connection from the literature table whose author is the person.

### Botany - Mentions of the person in works with a botanical context by others
*List of IDs: \<M-ID/R-ID\>*

Unordered list of IDs of manuscripts or printed works with a botanical connection in which the person is mentioned.

### Important works by the person without botanical context
*List of IDs*

Unordered list of IDs from the manuscripts or literature table whose author is the person, but which have no botanical connection.

### Mentions of the person in works without botanical context by others
*List of IDs*

Unordered list of IDs from the manuscripts or literature table in which the person is mentioned, but which have no botanical connection.
