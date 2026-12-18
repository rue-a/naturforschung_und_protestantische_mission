> [!NOTE]
> **Translation note** — English translation of `datentypen.md`, produced with the AI model DeepSeek-V4.1-Flash The German original remains the authoritative version. Identifiers, codes and literal values from the data (e.g. `ja`/`nein`, codelist codes, example strings) are left in German; internal links point to the translated `*_en.md` files.

# Data types

Description of the data types used in the data schemata.

## Generic data types

- **`Boolean`**: `ja` or `nein`
- **`Integer`**: A whole number without decimal or fractional parts.
- **`Decimal`**: A decimal number.
- **`String`**: A sequence of characters not specified in more detail.
- **`Structured String`**: A character string that follows a specific, predictable pattern for representing information (the _Date_ data type described below is one such structured string). Structured strings used in several fields are defined under **Special data types**; otherwise the definition is given directly in the documentation of the respective field.

## Special data types

### **`ID`**
An ID is an alphanumeric identifier, unique within this project, for objects (rows) in tables of this object. Assigning these identifiers allows unique links between tables. Every *ID* begins with a capital letter indicating the table in which the objects to be identified are located, usually followed by a number with 7 digits that is unique within the corresponding table.
	- `P1035000` (ID in the persons table)
	- `R0010000` (ID in the literature table)
	- `L0010500` (ID in the places table)
    - `M0013000` (ID in the manuscripts table)
    - `A0003000` (ID in the archives table)

The IDs of the collections table begin with the prefix `C-`, followed by a combination of letters.

The assignment of IDs is based on the idea of _Fractional Indexing_.

> [!TIP]
> **Fractional indexing variant with integers**
> A method for assigning positional values (IDs) in a sorted list in which large gaps are initially left between the values (e.g. 1000, 2000, 3000). When new entries are inserted, a value between two existing values is chosen – not necessarily the arithmetic mean, but any value within the free interval – in order to maintain the order without reassigning existing IDs.
>
> _Strategy for assigning values:_
>
> Between two existing IDs, the largest still-free interval is first used in tenths steps. Once these tenths steps are exhausted, smaller units within the remaining interval are used recursively (e.g. hundredths, thousandths). In this way the number space is divided systematically from coarse to fine, which in the long term allows many insertions without renumbering.
>
> _Example, alphabetically ordered list of names:_
> - 1000 – Albert
> - 2000 – Boris.
>
> The name Almut is to be inserted between Albert and Boris.
> Here the mean value 1500 can simply be chosen, _or better_, a value closer to 1000 than to 2000, since Almut is lexicographically closer to Albert than to Boris, e.g. 1200 or 1300:
> - 1000 – Albert
> - 1200 – Almut
> - 2000 – Boris.
>
> If Alma is then to be inserted between Albert (1000) and Almut (1200), the next tenths step 1100 is chosen:
> - 1000 – Albert
> - 1100 – Alma
> - 1200 – Almut
> - 2000 – Boris.
>
> If a further name, Alda, is to be inserted between Albert and Alma, the tenths steps between these two names are used up and the ID is chosen from the range of hundredths steps between 1000 and 1100:
> - 1000 – Albert
> - 1030 – Alda
> - 1100 – Alma
> - 1200 – Almut
> - 2000 – Boris.
>
> Once the hundredths steps between two values are also used up, the process continues in thousandths steps. In the present example the system fails after the thousandths steps are exhausted. To avoid this, the number of digits and the initial gaps of the initial IDs should be chosen generously enough that an exhaustion of the range later on is very unlikely. The advantage of the integer variant remains good legibility and simple manual handling.

### **`ISO_Date`**
Day-precise specification of a date in the format `YYYY-MM-DD` (ISO 8601).
	- `YYYY`: year with four digits
	- `MM`: month with two digits
	- `DD`: day with two digits
	- e.g.: `2025-04-08`

### **`ISO8601-2_Date`**
Specification of a time point precise to the day or year according to ISO 8601-1 ( [de](https://katalog.slub-dresden.de/id/211-DE30087040), [en](https://katalog.slub-dresden.de/id/211-IX30556316) ) and using the affixes defined in ISO 8601-2 ([en](https://katalog.slub-dresden.de/id/211-IX30556317), section 4.5) for indicating uncertainty.

The rules defined in ISO 8601-1 are restricted to day-, month- and year-precise specification of a time point. Thus the following string formats are valid:
- `YYYY-MM-DD`, e.g. `2025-04-08` ⇾ a time point on 8 April 2025,
- `YYYY-MM`, e.g. `2025-04` ⇾ a time point in April 2025,
- `YYYY`, e.g. `2025` ⇾ a time point in the year 2025.

ISO 8601-2 defines three affixes for indicating uncertainty in the specification of time points:
- `~`: specification estimated,
- `?`: specification uncertain,
- `%`: specification estimated and uncertain.

These symbols can either be used as a suffix, i.e. appended to the individual elements (day, month, year) of a time point, or as a prefix applying only to the following digit.
- `1872-06-12~` ⇾ `~` suffixed: the day (12th) is estimated (e.g. from travel speed).
- `1872-06?-12` ⇾ `?` suffixed: the month of June is an uncertain specification (e.g. only implicitly given).
- `1872-0?6-12` ⇾ `?` prefixed: the second digit of the month specification is uncertain (e.g. barely legible in the original).

### **`ISO8601-2_Period`**
Specification of a time span, constructed using two *ISO8601-2_Date* strings. The two *ISO8601-2_Date* strings represent the beginning and the end of the time span and are separated by a solidus symbol `/` (without surrounding spaces). If the beginning or the end of a time span is unknown, the corresponding unknown part is omitted.
- `1872-06-06/1827-06-12?` ⇾ from 6 June 1872 to about 12 June 1872.
- `1899/1907` ⇾ from 1899 to 1907
- `1698/1702-04-02` ⇾ time span begins sometime in the year 1698 and ends on 2 April 1702.
- `/1700` ⇾ time span ends sometime in the year 1700, beginning unknown.
- `1700/` ⇾ time span begins sometime in the year 1700, end unknown.

### **`ISO8601-2_Temporal`**
In this field, *ISO8601-2_Date* and *ISO8601-2_Period* strings are permitted.

### **`URL`**
A structured string according to [RFC3986](https://datatracker.ietf.org/doc/html/rfc3986), but restricted to the schema `https` (or, if necessary, `http`). URLs should always be copied into the document from the browser's address bar and never typed in by hand.

### **`Reference`**
In this field, *URL*, *Literature* (R-ID) and *Manuscript* (M-ID) strings are permitted. URLs entered here must be permalinks.

## Lists

If the value range of a field is a list (`List`), this means that several values are allowed. The values must be separated by the pipe symbol, surrounded by two spaces (`a | b | c`).

If the value range of a field is `List of <datatype>s`, the values of the list must correspond to the definitions above, e.g.: `List of Integers`.

Lists do not always have to contain several elements.

## Codelists

The suffix `from Codelist` can be appended to a generic data type. It means that the values must be selected from a predefined list of permitted values (a codelist). A codelist could, for example, be named `Nadelbäume` ('conifers') and contain the values `Fichte, Tanne, Kiefer, Lärche`. A data type could then be `String from Nadelbäume`. A list of values from a codelist would also be possible, e.g. `List of Strings from Nadelbäume`.

Codelists are to be defined in the *Codelisten* spreadsheet.
