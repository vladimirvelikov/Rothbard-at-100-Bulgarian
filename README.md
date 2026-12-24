# Rothbard at 100 — Bulgarian translation

Bulgarian translation project for *Rothbard at 100: A Tribute and Assessment*, edited by Stephan Kinsella and Hans-Hermann Hoppe (Papinian Press, Houston, Texas, and The Saif House, 2026). The original is published under the Creative Commons Attribution 4.0 International License (CC BY 4.0).

## Layout

| Path | Content |
|---|---|
| `source/` | Source PDF (kept locally only; 8.5 MB, excluded from Git by `.gitignore`) |
| `en/` | English text extracted from the PDF, one Markdown file per section |
| `en/images/` | Figures and the 13 scanned appendix pages |
| `en/appendix-ocr/` | Automatic OCR drafts of the appendix scans (unverified) |
| `bg/` | Bulgarian translation, one file per `en/` file, same structure |
| `tools/extract_pdf.py` | PDF → `en/` extractor (needs PyMuPDF) |
| `tools/check_parity.py` | Checks 1:1 structure between `en/` and `bg/` (Python 3 standard library only) |
| `glossary.md` | Terms, names, existing Bulgarian editions (draft, awaiting sign-off) |
| `style.md` | Translation and formatting rules (draft, awaiting sign-off) |

## Source

- PDF: `rothbard-100-2026-12-02.pdf`, downloaded from https://propertyandfreedom.org/books/rothbard-100/ (336 pages, 8,581,877 bytes, SHA-256 `5ed900f82623de6930bae2213a1d304d6eea78eb479fcf47a62d9e1493742196`).
- No EPUB, DOCX or Markdown download was linked on that page.
- Errata: https://propertyandfreedom.org/books/rothbard-100/errata/

## English files (measured)

Word counts are whitespace-separated tokens of the Markdown, including footnote text and Markdown markers. The appendix OCR drafts are counted separately.

| File | Words | OCR draft words | Footnotes |
|---|---:|---:|---:|
| `00-frontmatter.md` | 539 | – | 0 |
| `01-preface.md` | 1,594 | – | 8 |
| `02-introduction.md` | 4,805 | – | 10 |
| `03-part-one.md` | 3 | – | 0 |
| `04-ch01-hoppe-coming-of-age-with-murray.md` | 6,719 | – | 14 |
| `05-ch02-barr-the-last-lecture.md` | 1,310 | – | 2 |
| `06-ch03-dilorenzo-inspiring-courageous-intellect.md` | 2,190 | – | 5 |
| `07-ch04-french-remembering-rothbard.md` | 2,668 | – | 17 |
| `08-ch05-hulsmann-three-channels-of-asset-inflation.md` | 12,905 | – | 32 |
| `09-ch06-iglody-man-across-the-hall.md` | 3,320 | – | 6 |
| `10-ch07-jacob-mises-university-1990.md` | 2,204 | – | 8 |
| `11-ch08-kinsella-mises-rothbard-hoppe-framework.md` | 8,809 | – | 59 |
| `12-ch09-tucker-murray-rothbard-i-knew.md` | 4,441 | – | 18 |
| `13-part-two.md` | 3 | – | 0 |
| `14-ch10-ammous-ode-to-an-intellectual-hero.md` | 3,989 | – | 10 |
| `15-ch11-carpio-statelessness-and-kritarchy.md` | 4,080 | – | 25 |
| `16-ch12-chiocca-first-knight-of-libertarianism.md` | 1,837 | – | 6 |
| `17-ch13-deist-rothbards-political-genius.md` | 3,250 | – | 11 |
| `18-ch14-durr-property-rights-key-to-anarchy.md` | 2,462 | – | 12 |
| `19-ch15-fusillo-rothbard-philosopher-of-law.md` | 4,810 | – | 29 |
| `20-ch16-gabb-appreciation-from-england.md` | 4,844 | – | 9 |
| `21-ch17-howden-privatizing-entry-dissolving-borders.md` | 3,142 | – | 22 |
| `22-ch18-polleit-defense-of-extreme-apriorism.md` | 5,834 | – | 32 |
| `23-ch19-sima-one-big-liberty-master-button.md` | 2,645 | – | 8 |
| `24-ch20-taghizadegan-demystification-of-economics.md` | 2,823 | – | 0 |
| `25-appendix-rothbards-unlv-evaluation-and-syllabus.md` | 756 | 4,583 | 1 |
| `26-bibliography.md` | 8,023 | – | 0 |
| `27-editors-and-contributors.md` | 864 | – | 0 |
| `28-about-the-property-and-freedom-society.md` | 341 | – | 0 |
| **Total** | **101,210** | **4,583** | **344** |

## Not extracted

- The English back-of-book index, PDF pages 315–326 (printed pages 303–314), is intentionally not extracted. The Bulgarian index must be built from the final Bulgarian layout.
- Cover (PDF page 1) and back cover (PDF page 336) are images only.

## Checks

```
python3 tools/check_parity.py --self en   # footnote integrity of the English files
python3 tools/check_parity.py             # en/ vs bg/ parity
```
