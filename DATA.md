## 1. Files overview

| File | Ads | Unique ads* | Dup % | Occupation info*** | Data/IT unique** | IT share** | Text median (chars) |
|---|---|---|---|---|---|---|---|
| 2006.jsonl | 245,227 | 206,054 | 16.0 | **none** | – | – | 805 |
| 2007.jsonl | 284,105 | 232,103 | 18.3 | codes from Jun, ~all by Dec (18 % of ads) | (926) | (0.40 %) | 1,010 |
| 2008.jsonl | 265,223 | 231,781 | 12.6 | old code only | 8,668 | 3.74 % | 1,122 |
| 2009.jsonl | 196,124 | 176,277 | 10.1 | old code only | 7,093 | 4.02 % | 1,106 |
| 2010.jsonl | 289,254 | 257,565 | 11.0 | old code only | 11,475 | 4.46 % | 1,228 |
| 2011.jsonl | 364,688 | 318,802 | 12.6 | old code only | 16,383 | 5.14 % | 1,392 |
| 2012.jsonl | 379,358 | 328,192 | 13.5 | old code only | 16,355 | 4.98 % | 1,461 |
| 2013.jsonl | 390,053 | 338,939 | 13.1 | old code only | 13,844 | 4.08 % | 1,498 |
| 2014.jsonl | 451,985 | 377,436 | 16.5 | old code only | 15,445 | 4.09 % | 1,691 |
| 2015.jsonl | 613,513 | 479,859 | 21.8 | old code only | 19,641 | 4.09 % | 1,863 |
| 2016.jsonl | 718,046 | 548,165 | 23.7 | old code only | 26,011 | 4.75 % | 2,011 |
| 2017.jsonl | 715,291 | 543,794 | 24.0 | old code only | 29,624 | 5.45 % | 2,178 |
| 2018.jsonl | 682,969 | 497,762 | 27.1 | old code only | 32,731 | 6.58 % | 2,434 |
| 2019.jsonl | 640,257 | 470,039 | 26.6 | old code only | 33,019 | 7.02 % | 2,586 |
| 2020.jsonl | 490,713 | 350,242 | 28.6 | code + labels | 25,730 | 7.35 % | 2,610 |
| 2021.jsonl | 730,824 | 509,767 | 30.2 | code + labels | 41,308 | 8.10 % | 2,622 |
| 2022.jsonl | 1,082,795 | 659,638 | 39.1 | code + labels | 50,175 | 7.61 % | 2,855 |
| 2023.jsonl | 1,028,074 | 539,615 | 47.5 | code + labels | 37,713 | 6.99 % | 2,721 |
| 2024.jsonl | 717,094 | 448,277 | 37.5 | code + labels | 32,270 | 7.20 % | 2,812 |
| 2025.jsonl | 582,241 | 422,999 | 27.3 | code + labels | 30,422 | 7.19 % | 2,957 |
| 2026-Q1.jsonl | 153,287 | 123,954 | 19.1 | code + labels | 8,024 | 6.47 % | 2,960 |
| 2026-Q2.jsonl | 140,808 | 111,334 | 20.9 | labels (code on 93 %) | 6,854 | 6.16 % | 3,000 |
| 2026-Q3.jsonl | 129,721 | 104,748 | 19.3 | labels (code on 90 %) | 6,670 | 6.37 % | 3,105 |

\* Within each file: drop ads with a missing/empty/whitespace-only headline or description, sort by `publication_date`, then keep the first ad per description after lowercasing and removing all whitespace. Dup % also counts the empty ads. IT and text median are computed on the unique ads.
\*\* Native label where present, otherwise old code → taxonomy. **Does not include the 6 missing IT codes (§4.3)** → 2008–2013 IT is undercounted by ~20–40 %. Approx. corrected IT share: 2008 ≈5.2 %, 2009 ≈4.9 %, 2010 ≈5.3 %, 2011 ≈6.2 %, 2012 ≈6.1 %, 2013 ≈4.9 %.
\*\*\* **Code** = `occupation_legacy_id` (raw: `occupation.legacy_ams_taxonomy_id`), Arbetsförmedlingen's old ID for the occupation name, e.g. `2419` = Systemutvecklare/Programmerare. Counted as present when set and not `"0"` (`"0"` = unknown, used for almost all 2006 ads). **Labels** = the text labels `occupation`, `occupation_group` and `occupation_field` (only from 2020). "Old code only" = Data/IT comes from mapping the code to the `occupation_field` it has in 2020+ ads; "code + labels" = Data/IT comes from `occupation_field` directly.

2026 only covers Q1–Q3 (data downloaded Nov 2026).
