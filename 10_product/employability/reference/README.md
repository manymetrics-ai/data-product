# reference

Reference tables that become the Gold dimensions. Each row maps the labels and codes used by the sources to one common code.

| File | Gold table | Common code | Mapped source labels |
|---|---|---|---|
| `education_level.csv` | `dim_education_level` | ISCED 2011 groups as Eurostat codes them (`ED0-2`, `ED3_4`, `ED5-8`...) | INE "Nivel de formación alcanzado"; Eurostat `isced11` |
| `field_of_education.csv` | `dim_field_of_education` | ISCED-F 2013 broad fields (`00` to `10`, `99`) | INE "Sector del nivel de formación alcanzado" |
| `territory.csv` | `dim_territory` | Eurostat country codes (`ES`, `EU27_2020`) | INE territory code; Eurostat `geo` |

INE labels are matched after collapsing repeated spaces and ignoring case.
